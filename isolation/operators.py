import bpy
from bpy.types import Operator
from bpy.props import StringProperty, EnumProperty
from ..utils import (
    find_path_to_layer_collection,
    store_states,
    get_collection_descendants,
    _original_theme_colors,
    reset_theme_colors,
    find_layer_collection,
    build_layer_collection_map,
    build_exclude_map
)

# --- Collection Isolation Logic & Helpers ---

def get_selected_collections(context):
    selected_colls = []
    
    # Try to find selected collections in Outliner
    if context.area.type == 'OUTLINER':
        selected_colls = [item for item in context.selected_ids if isinstance(item, bpy.types.Collection)]
    else:
        outliner_area = next((area for area in context.window.screen.areas if area.type == 'OUTLINER'), None)
        if outliner_area:
            region = next((r for r in outliner_area.regions if r.type == 'WINDOW'), None)
            if region:
                try:
                    with context.temp_override(area=outliner_area, region=region):
                        selected_colls = [item for item in context.selected_ids if isinstance(item, bpy.types.Collection)]
                except Exception:
                    pass
                    
    # Fallback to active layer collection's collection if no selection in outliner
    if not selected_colls and context.view_layer.active_layer_collection:
        selected_colls = [context.view_layer.active_layer_collection.collection]
        
    return selected_colls


def apply_collection_isolation(context, is_selection_mode, target_collections):
    view_layer = context.view_layer
    
    # Build layer collection map once for O(1) lookups
    lc_map = {}
    build_layer_collection_map(view_layer.layer_collection, lc_map)

    # Get collection hierarchy for branch visibility
    branch_collections = set()
    content_collections = set()
    for coll in target_collections:
        get_collection_descendants(coll, branch_collections)
        get_collection_descendants(coll, content_collections)
        lc = lc_map.get(coll)
        if lc:
            path = []
            find_path_to_layer_collection(view_layer.layer_collection, lc, path)
            for ancestor_lc in path:
                branch_collections.add(ancestor_lc.collection)

    if is_selection_mode:
        for coll in bpy.data.collections:
            coll.hide_select = coll not in branch_collections
        # Only update objects directly in the Master Collection
        for obj in context.scene.collection.objects:
            obj.hide_select = not any(c in content_collections for c in obj.users_collection)
    else: # Viewport Mode
        # Recursively set visibility for Layer Collections
        def set_lc_visibility_recursive(lc):
            lc.hide_viewport = lc.collection not in branch_collections
            for child in lc.children:
                set_lc_visibility_recursive(child)
        set_lc_visibility_recursive(view_layer.layer_collection)
        
        # Only update objects directly in the Master Collection
        for obj in context.scene.collection.objects:
            is_in_content = any(c in content_collections for c in obj.users_collection)
            try:
                obj.hide_set(not is_in_content, view_layer=view_layer)
            except RuntimeError:
                pass


def reapply_active_isolations(context, target_collections):
    scene = context.scene
    if scene.kt_isolate_selection_active:
        apply_collection_isolation(context, True, target_collections)
    if scene.kt_isolate_viewport_active:
        apply_collection_isolation(context, False, target_collections)


class OUTLINER_OT_isolate_collection_toggle(Operator):
    """
    Isolates the selected collection's branch for selection or visibility, 
    or restores the previous state.
    """
    bl_idname = "outliner.isolate_collection_toggle"
    bl_label = "Isolate Collection"
    bl_description = "Isolates the selected collection's branch or restores the previous state"
    bl_options = {'REGISTER', 'UNDO'}

    isolate_mode: EnumProperty( # type:ignore
        name="Isolate Mode",
        items=[
            ('SELECTION', "Selection", "Isolate for selection"),
            ('VIEWPORT', "Viewport", "Isolate for viewport visibility"),
        ]
    )

    def force_ui_update(self, context):
        """Forces a redraw of all areas to show theme color changes immediately."""
        for window in context.window_manager.windows:
            for area in window.screen.areas:
                area.tag_redraw()

    @classmethod
    def poll(cls, context):
        if context.scene.kt_isolate_selection_active or context.scene.kt_isolate_viewport_active:
            return True
        return len(get_selected_collections(context)) > 0

    def execute(self, context):
        scene = context.scene
        view_layer = context.view_layer

        is_selection_mode = self.isolate_mode == 'SELECTION'
        active_flag_name = 'kt_isolate_selection_active' if is_selection_mode else 'kt_isolate_viewport_active'
        is_currently_active = getattr(scene, active_flag_name)

        # --- CASE 1: Turn OFF isolate mode and RESTORE ---
        if is_currently_active:
            # Build layer collection map once for O(1) lookups
            lc_map = {}
            if not is_selection_mode:
                build_layer_collection_map(view_layer.layer_collection, lc_map)

            for stored_state in scene.kt_stored_collection_states:
                coll = bpy.data.collections.get(stored_state.name)
                if not coll: continue
                if is_selection_mode:
                    coll.hide_select = stored_state.hide_select
                else:
                    lc = lc_map.get(coll)
                    if lc:
                        lc.hide_viewport = stored_state.hide_viewport
            
            for stored_state in scene.kt_stored_object_states:
                obj = bpy.data.objects.get(stored_state.name)
                if not obj: continue
                if is_selection_mode:
                    obj.hide_select = stored_state.hide_select
                else:
                    try:
                        obj.hide_set(stored_state.hide_viewport, view_layer=view_layer)
                    except RuntimeError:
                        pass

            setattr(scene, active_flag_name, False)

            # Only reset colors and clear data if BOTH modes are turned off
            if not scene.kt_isolate_selection_active and not scene.kt_isolate_viewport_active:
                reset_theme_colors()
                scene.kt_stored_collection_states.clear()
                scene.kt_stored_object_states.clear()
                scene.kt_isolated_collections.clear()

            self.report({'INFO'}, f"{self.isolate_mode.capitalize()} restored")
            self.force_ui_update(context)
            return {'FINISHED'}

        # --- CASE 2: Turn ON isolate mode and ISOLATE ---
        target_collections = get_selected_collections(context)
        if not target_collections:
            self.report({'ERROR'}, "No collection selected or active")
            return {'CANCELLED'}

        # Only store states and set theme if this is the first activation
        if not scene.kt_isolate_selection_active and not scene.kt_isolate_viewport_active:
            store_states(context)
            if not _original_theme_colors:
                theme = context.preferences.themes[0].outliner.space
                _original_theme_colors["header"] = theme.header[:]
            
            theme = context.preferences.themes[0].outliner.space
            theme.header = (0.8, 0.2, 0.1, 0.7)

        # Track the isolated collections by name
        scene.kt_isolated_collections.clear()
        for coll in target_collections:
            item = scene.kt_isolated_collections.add()
            item.name = coll.name

        apply_collection_isolation(context, is_selection_mode, target_collections)

        setattr(scene, active_flag_name, True)
        
        if len(target_collections) == 1:
            coll_desc = f"'{target_collections[0].name}'"
        else:
            coll_desc = f"{len(target_collections)} collections"
            
        self.report({'INFO'}, f"Isolated {self.isolate_mode.lower()} of {coll_desc}")
        self.force_ui_update(context)
        return {'FINISHED'}


class OUTLINER_OT_isolate_collection_add(Operator):
    """
    Adds selected collections to the current collection isolation.
    """
    bl_idname = "outliner.isolate_collection_add"
    bl_label = "Add to Isolate"
    bl_description = "Add selected collections to the current isolation"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        scene = context.scene
        # Must be isolating currently
        if not (scene.kt_isolate_selection_active or scene.kt_isolate_viewport_active):
            return False
        return len(get_selected_collections(context)) > 0

    def execute(self, context):
        scene = context.scene
        selected_colls = get_selected_collections(context)
        if not selected_colls:
            self.report({'ERROR'}, "No collection selected to add")
            return {'CANCELLED'}

        current_names = {item.name for item in scene.kt_isolated_collections}
        added_count = 0

        for coll in selected_colls:
            if coll.name not in current_names:
                item = scene.kt_isolated_collections.add()
                item.name = coll.name
                added_count += 1

        if added_count > 0:
            target_collections = []
            for item in scene.kt_isolated_collections:
                coll = bpy.data.collections.get(item.name)
                if coll:
                    target_collections.append(coll)

            reapply_active_isolations(context, target_collections)
            self.report({'INFO'}, f"Added {added_count} collection(s) to isolation")
            
            # Redraw viewports and outliners
            for window in context.window_manager.windows:
                for area in window.screen.areas:
                    area.tag_redraw()
        else:
            self.report({'INFO'}, "Selected collection(s) are already isolated")

        return {'FINISHED'}


class OUTLINER_OT_isolate_collection_remove(Operator):
    """
    Removes selected collections from the current collection isolation.
    """
    bl_idname = "outliner.isolate_collection_remove"
    bl_label = "Remove from Isolate"
    bl_description = "Remove selected collections from the current isolation"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        scene = context.scene
        # Must be isolating currently
        if not (scene.kt_isolate_selection_active or scene.kt_isolate_viewport_active):
            return False
        return len(get_selected_collections(context)) > 0

    def execute(self, context):
        scene = context.scene
        selected_colls = get_selected_collections(context)
        if not selected_colls:
            self.report({'ERROR'}, "No collection selected to remove")
            return {'CANCELLED'}

        to_remove_names = {coll.name for coll in selected_colls}
        remaining_names = [item.name for item in scene.kt_isolated_collections if item.name not in to_remove_names]
        removed_count = len(scene.kt_isolated_collections) - len(remaining_names)

        if removed_count > 0:
            scene.kt_isolated_collections.clear()
            for name in remaining_names:
                scene.kt_isolated_collections.add().name = name

            if not remaining_names:
                # If no collections remain, restore all original states completely
                if scene.kt_isolate_selection_active:
                    bpy.ops.outliner.isolate_collection_toggle(isolate_mode='SELECTION')
                if scene.kt_isolate_viewport_active:
                    bpy.ops.outliner.isolate_collection_toggle(isolate_mode='VIEWPORT')
                self.report({'INFO'}, "All collections removed from isolation. Restored original state.")
                return {'FINISHED'}

            target_collections = []
            for name in remaining_names:
                coll = bpy.data.collections.get(name)
                if coll:
                    target_collections.append(coll)

            reapply_active_isolations(context, target_collections)
            self.report({'INFO'}, f"Removed {removed_count} collection(s) from isolation")
            
            # Redraw viewports and outliners
            for window in context.window_manager.windows:
                for area in window.screen.areas:
                    area.tag_redraw()
        else:
            self.report({'INFO'}, "Selected collection(s) are not in isolation")

        return {'FINISHED'}


# --- Object Type Isolation Logic & Helpers ---

BLENDER_TYPE_MAP = {
    'mesh': 'MESH',
    'curve': 'CURVE',
    'surface': 'SURFACE',
    'meta': 'META',
    'font': 'FONT',
    'curves': 'CURVES',
    'pointcloud': 'POINTCLOUD',
    'volume': 'VOLUME',
    'grease_pencil': 'GREASEPENCIL',
    'armature': 'ARMATURE',
    'lattice': 'LATTICE',
    'empty': 'EMPTY',
    'light': 'LIGHT',
    'light_probe': 'LIGHT_PROBE',
    'camera': 'CAMERA',
    'speaker': 'SPEAKER',
    'collection_instance': 'COLLECTION_INSTANCE',
    'linked': 'LINKED',
}

TYPE_INDICES = {
    'mesh': 0,
    'curve': 1,
    'surface': 2,
    'meta': 3,
    'font': 4,
    'curves': 5,
    'pointcloud': 6,
    'volume': 7,
    'grease_pencil': 8,
    'armature': 9,
    'lattice': 10,
    'empty': 11,
    'light': 12,
    'light_probe': 13,
    'camera': 14,
    'speaker': 15,
    'collection_instance': 16,
    'linked': 17,
}

VIEWPORT_TYPES = {
    'mesh': 'show_object_viewport_mesh',
    'curve': 'show_object_viewport_curve',
    'surface': 'show_object_viewport_surf',
    'meta': 'show_object_viewport_meta',
    'font': 'show_object_viewport_font',
    'curves': 'show_object_viewport_curves',
    'pointcloud': 'show_object_viewport_pointcloud',
    'volume': 'show_object_viewport_volume',
    'grease_pencil': 'show_object_viewport_grease_pencil',
    'armature': 'show_object_viewport_armature',
    'lattice': 'show_object_viewport_lattice',
    'empty': 'show_object_viewport_empty',
    'light': 'show_object_viewport_light',
    'light_probe': 'show_object_viewport_light_probe',
    'camera': 'show_object_viewport_camera',
    'speaker': 'show_object_viewport_speaker',
}

def get_object_special_type(obj):
    """
    Returns special type of the object (collection instance or linked).
    """
    if obj.instance_type == 'COLLECTION' and obj.instance_collection:
        return 'collection_instance'
    
    if obj.library is not None:
        return 'linked'
    
    return None

def get_object_category(obj):
    """
    Returns object category for isolation.
    Special types take precedence.
    """
    special_type = get_object_special_type(obj)
    if special_type:
        return special_type
    return obj.type.lower()

def validate_object_type(operator, object_type):
    """Validate if the object type is valid."""
    valid_types = set(BLENDER_TYPE_MAP.keys()) | {'all', 'show_all', 'hide_all'}
    if object_type not in valid_types:
        operator.report({'ERROR'}, f"Unknown object type: {object_type}")
        return False
    return True

def toggle_isolated_list(scene, type_index, prop_name):
    """Toggle the isolation state for a given type index in the scene property."""
    isolated_list = list(getattr(scene, prop_name))
    isolated_list[type_index] = not isolated_list[type_index]
    setattr(scene, prop_name, isolated_list)
    return isolated_list

def is_object_in_view_layer(obj, exclude_map):
    """Check if an object is accessible in the current view layer using pre-built exclude_map."""
    if not obj.users_collection:
        return True  # Master Collection is never excluded
    for collection in obj.users_collection:
        if not exclude_map.get(collection, True):
            return True
    return False

def matches_object_type(obj, object_type):
    """
    Checks if the object matches the specified type.
    """
    category = get_object_category(obj)
    return category == object_type

def apply_visibility_isolation(scene, space_data, isolated_list):
    """
    Applies visibility isolation state to all objects.
    """
    any_isolated = any(isolated_list)
    
    collection_instance_isolated = isolated_list[TYPE_INDICES['collection_instance']]
    linked_isolated = isolated_list[TYPE_INDICES['linked']]
    special_types_isolated = collection_instance_isolated or linked_isolated
    
    view_layer = bpy.context.view_layer
    exclude_map = {}
    build_exclude_map(view_layer.layer_collection, exclude_map)
    
    if not any_isolated:
        for attr_name in VIEWPORT_TYPES.values():
            setattr(space_data, attr_name, True)
        
        for obj in scene.objects:
            if is_object_in_view_layer(obj, exclude_map):
                try:
                    obj.hide_set(False)
                except RuntimeError:
                    pass
        return
    
    if special_types_isolated:
        for attr_name in VIEWPORT_TYPES.values():
            setattr(space_data, attr_name, True)
        
        for obj in scene.objects:
            if not is_object_in_view_layer(obj, exclude_map):
                continue
            
            category = get_object_category(obj)
            type_idx = TYPE_INDICES.get(category)
            
            if type_idx is not None:
                should_show = isolated_list[type_idx]
                try:
                    obj.hide_set(not should_show)
                except RuntimeError:
                    pass
            else:
                try:
                    obj.hide_set(True)
                except RuntimeError:
                    pass
    else:
        for obj_type, attr_name in VIEWPORT_TYPES.items():
            type_idx = TYPE_INDICES.get(obj_type)
            if type_idx is not None:
                setattr(space_data, attr_name, isolated_list[type_idx])
        
        for obj in scene.objects:
            special_type = get_object_special_type(obj)
            if special_type and is_object_in_view_layer(obj, exclude_map):
                try:
                    obj.hide_set(True)
                except RuntimeError:
                    pass


class VIEW3D_OT_toggle_object_selectability(Operator):
    bl_idname = "view3d.toggle_object_selectability"
    bl_label = "Toggle Object Selectability"
    bl_description = "Toggle selectability isolation of objects of this type in viewport"
    bl_options = {'REGISTER', 'UNDO'}

    object_type: StringProperty()  # type: ignore

    def execute(self, context):
        scene = context.scene

        if self.object_type == 'all':
            scene.k_tools_isolated_selectability = [False] * 18
            for obj in scene.objects:
                obj.hide_select = False
            self.report({'INFO'}, "Made all objects selectable")
            return {'FINISHED'}

        if not validate_object_type(self, self.object_type):
            return {'CANCELLED'}

        type_index = TYPE_INDICES[self.object_type]
        isolated_list = toggle_isolated_list(scene, type_index, 'k_tools_isolated_selectability')
        any_isolated = any(isolated_list)

        if not any_isolated:
            for obj in scene.objects:
                obj.hide_select = False
            self.report({'INFO'}, "All object types are now selectable")
        else:
            for obj in scene.objects:
                category = get_object_category(obj)
                type_idx = TYPE_INDICES.get(category)
                
                if type_idx is not None:
                    obj.hide_select = not isolated_list[type_idx]
                else:
                    obj.hide_select = True

            selected_count = sum(scene.k_tools_isolated_selectability)
            self.report({'INFO'}, f"Isolated selectability for {selected_count} object type(s)")

        return {'FINISHED'}


class VIEW3D_OT_select_object_type(Operator):
    bl_idname = "view3d.select_object_type"
    bl_label = "Select Object Type"
    bl_description = "Select all objects of this type in the scene"
    bl_options = {'REGISTER', 'UNDO'}

    object_type: StringProperty()  # type: ignore
    action: EnumProperty(  # type: ignore
        items=[
            ('SELECT', 'Select', 'Select objects of this type'),
            ('DESELECT', 'Deselect', 'Deselect objects of this type'),
            ('TOGGLE', 'Toggle', 'Toggle selection of objects of this type')
        ],
        default='SELECT'
    )

    def execute(self, context):
        if not validate_object_type(self, self.object_type):
            return {'CANCELLED'}

        selected_count = 0
        skipped_count = 0
        view_layer = context.view_layer
        exclude_map = {}
        build_exclude_map(view_layer.layer_collection, exclude_map)

        for obj in context.scene.objects:
            if not matches_object_type(obj, self.object_type):
                continue
            
            if not is_object_in_view_layer(obj, exclude_map):
                skipped_count += 1
                continue
            
            try:
                # Wrap hide_get check to be absolutely safe
                is_hidden = obj.hide_viewport or obj.hide_get()
            except RuntimeError:
                is_hidden = True
            
            if is_hidden:
                skipped_count += 1
                continue
            
            try:
                if self.action == 'SELECT':
                    obj.select_set(True)
                    selected_count += 1
                elif self.action == 'DESELECT':
                    obj.select_set(False)
                elif self.action == 'TOGGLE':
                    obj.select_set(not obj.select_get())
                    if obj.select_get():
                        selected_count += 1
            except RuntimeError:
                skipped_count += 1
                continue

        if self.action == 'SELECT':
            message = f"Selected {selected_count} {self.object_type} object(s)"
            if skipped_count > 0:
                message += f" ({skipped_count} not in view layer or hidden)"
            self.report({'INFO'}, message)
        elif self.action == 'DESELECT':
            message = f"Deselected {self.object_type} objects"
            if skipped_count > 0:
                message += f" ({skipped_count} not in view layer or hidden)"
            self.report({'INFO'}, message)
        else:
            message = f"Toggled selection for {self.object_type} objects"
            if skipped_count > 0:
                message += f" ({skipped_count} not in view layer or hidden)"
            self.report({'INFO'}, message)

        return {'FINISHED'}


class VIEW3D_OT_toggle_object_type(Operator):
    bl_idname = "view3d.toggle_object_type"
    bl_label = "Toggle Object Type"
    bl_description = "Toggle isolation of selected object type in viewport"
    bl_options = {'REGISTER', 'UNDO'}

    object_type: StringProperty()  # type: ignore

    def execute(self, context):
        space_data = context.space_data
        scene = context.scene

        if self.object_type in ('show_all', 'hide_all'):
            scene.k_tools_isolated_types = [False] * 18
            visibility = self.object_type == 'show_all'
            
            for attr_name in VIEWPORT_TYPES.values():
                setattr(space_data, attr_name, visibility)
            
            for obj in scene.objects:
                try:
                    obj.hide_set(not visibility)
                except RuntimeError:
                    pass
            
            return {'FINISHED'}

        if not validate_object_type(self, self.object_type):
            return {'CANCELLED'}

        type_index = TYPE_INDICES[self.object_type]
        isolated_list = toggle_isolated_list(scene, type_index, 'k_tools_isolated_types')
        
        apply_visibility_isolation(scene, space_data, isolated_list)
        
        for area in context.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()

        return {'FINISHED'}
