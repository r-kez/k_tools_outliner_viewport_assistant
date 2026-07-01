import bpy
from bpy.types import Operator
from bpy.props import IntProperty, EnumProperty
from ..utils import (
    find_layer_collection,
    get_collection_descendants,
    build_parent_map,
    get_all_objects_recursive,
    set_color_recursively
)

# --- Helper functions specific to Groups ---

def apply_recursive_view_layer_setting(layer_collection, mode):
    """
    Recursively applies a view layer setting (Holdout, Indirect Only, or Default)
    to a layer_collection and all its children.
    """
    layer_collection.exclude = False

    if mode == 'HOLDOUT':
        layer_collection.holdout = True
        layer_collection.indirect_only = False
    elif mode == 'INDIRECT':
        layer_collection.holdout = False
        layer_collection.indirect_only = True
    else: # 'DEFAULT' mode
        layer_collection.holdout = False
        layer_collection.indirect_only = False
        
    for child in layer_collection.children:
        apply_recursive_view_layer_setting(child, mode)


def get_layer_mode(layer_item, context):
    """
    Checks the status of the first collection in a layer item to determine
    the representative mode for the UI.
    """
    if not layer_item.collections:
        return 'DEFAULT'

    first_collection = None
    for col_item in layer_item.collections:
        if col_item.collection:
            first_collection = col_item.collection
            break
    
    if not first_collection:
        return 'DEFAULT'

    root_lc = context.view_layer.layer_collection
    target_lc = find_layer_collection(root_lc, first_collection)

    if not target_lc:
        return 'DEFAULT'

    if target_lc.holdout:
        return 'HOLDOUT'
    if target_lc.indirect_only:
        return 'INDIRECT'
    
    return 'DEFAULT'


def groups_store_states(context):
    """Saves current selection and viewport visibility state of all collections for Groups mode."""
    scene = context.scene
    scene.kt_groups_stored_states.clear()
    
    root_lc = context.view_layer.layer_collection
    lc_map = {}
    
    def map_recursive(lc):
        if lc.collection:
            lc_map[lc.collection] = lc
        for child in lc.children:
            map_recursive(child)
            
    map_recursive(root_lc)
    
    for coll in bpy.data.collections:
        item = scene.kt_groups_stored_states.add()
        item.name = coll.name
        item.hide_select = coll.hide_select
        
        lc = lc_map.get(coll)
        if lc:
            item.hide_viewport = lc.hide_viewport


def set_property_recursive(layer_collection, path_collections, property_name):
    """Sets a property based on whether the collection is in the approved path."""
    is_in_path = layer_collection.collection in path_collections
    value = not is_in_path # True to hide/disable, False to show/enable

    if property_name == 'hide_select':
        layer_collection.collection.hide_select = value
    else:
        setattr(layer_collection, property_name, value)

    for child in layer_collection.children:
        set_property_recursive(child, path_collections, property_name)


# --- Operators ---

class LAYER_OT_apply_color_tag(Operator):
    """Applies the layer's color tag to all collections in the layer and all their children."""
    bl_idname = "layer_list.apply_color_tag"
    bl_label = "Apply Color Tag to Collections"
    bl_description = "Applies the layer's color tag to all collections in the layer and their children (recursively)"

    @classmethod
    def poll(cls, context):
        if not context.scene.kt_layer_list:
            return False
        return context.scene.kt_layer_list_index >= 0

    def execute(self, context):
        layer = context.scene.kt_layer_list[context.scene.kt_layer_list_index]
        layer_color = layer.color_tag

        for col_item in layer.collections:
            if col_item.collection:
                set_color_recursively(col_item.collection, layer_color)

        return {'FINISHED'}


class LAYER_OT_set_view_layer_mode(Operator):
    """Recursively sets the view layer mode for all collections in a layer."""
    bl_idname = "layer_list.set_view_layer_mode"
    bl_label = "Set View Layer Mode (Recursive)"
    bl_options = {'REGISTER', 'UNDO'}

    layer_index: IntProperty() # type: ignore
    mode: EnumProperty(
        items=[
            ('DEFAULT', "Default", "Set as regular visibility"),
            ('HOLDOUT', "Holdout", "Set as holdout (mask)"),
            ('INDIRECT', "Indirect Only", "Set as indirect only (shadow catcher)")
        ]
    ) # type: ignore

    @classmethod
    def poll(cls, context):
        return len(context.scene.kt_layer_list) > 0

    def execute(self, context):
        if self.layer_index >= len(context.scene.kt_layer_list):
            return {'CANCELLED'}
            
        layer_item = context.scene.kt_layer_list[self.layer_index]
        root_layer_collection = context.view_layer.layer_collection

        for collection_item in layer_item.collections:
            if collection_item.collection:
                target_lc = find_layer_collection(root_layer_collection, collection_item.collection)
                if target_lc:
                    apply_recursive_view_layer_setting(target_lc, self.mode)
        
        return {'FINISHED'}


class LAYER_OT_add(Operator):
    bl_idname = "layer_list.add"
    bl_label = "Add Layer"
    
    def execute(self, context):
        scene = context.scene
        layer = scene.kt_layer_list.add()
        layer.name = f"Layer {len(scene.kt_layer_list)}"
        scene.kt_layer_list_index = len(scene.kt_layer_list) - 1
        return {'FINISHED'}


class LAYER_OT_remove(Operator):
    bl_idname = "layer_list.remove"
    bl_label = "Remove Layer"
    
    @classmethod
    def poll(cls, context):
        return len(context.scene.kt_layer_list) > 0
        
    def execute(self, context):
        scene = context.scene
        index = scene.kt_layer_list_index
        scene.kt_layer_list.remove(index)
        if index >= len(scene.kt_layer_list):
            scene.kt_layer_list_index = len(scene.kt_layer_list) - 1
        return {'FINISHED'}


class LAYER_OT_move(Operator):
    bl_idname = "layer_list.move"
    bl_label = "Move Layer"
    direction: EnumProperty(items=[('UP', 'Up', ''), ('DOWN', 'Down', '')]) # type: ignore
    
    @classmethod
    def poll(cls, context):
        return len(context.scene.kt_layer_list) > 0
        
    def execute(self, context):
        scene = context.scene
        idx = scene.kt_layer_list_index
        new_idx = idx - 1 if self.direction == 'UP' else idx + 1
        if 0 <= new_idx < len(scene.kt_layer_list):
            scene.kt_layer_list.move(idx, new_idx)
            scene.kt_layer_list_index = new_idx
        return {'FINISHED'}


class LAYER_OT_add_collection(Operator):
    bl_idname = "layer_list.add_collection"
    bl_label = "Add Collection to Layer"
    
    @classmethod
    def poll(cls, context):
        return (context.scene.kt_layer_list_index >= 0 and
                context.view_layer.active_layer_collection is not None)
                
    def execute(self, context):
        scene = context.scene
        layer = scene.kt_layer_list[scene.kt_layer_list_index]
        active_collection = context.view_layer.active_layer_collection.collection
        
        # Avoid adding duplicates
        if any(c.collection == active_collection for c in layer.collections):
            self.report({'INFO'}, f"Collection '{active_collection.name}' is already in this layer.")
            return {'CANCELLED'}
            
        col_item = layer.collections.add()
        col_item.name = active_collection.name
        col_item.collection = active_collection
        return {'FINISHED'}


class LAYER_OT_remove_collection(Operator):
    bl_idname = "layer_list.remove_collection"
    bl_label = "Remove Collection from Layer"
    
    @classmethod
    def poll(cls, context):
        if context.scene.kt_layer_list_index < 0:
            return False
        layer = context.scene.kt_layer_list[context.scene.kt_layer_list_index]
        return context.scene.kt_collection_list_index < len(layer.collections)
        
    def execute(self, context):
        scene = context.scene
        layer = scene.kt_layer_list[scene.kt_layer_list_index]
        index = scene.kt_collection_list_index
        layer.collections.remove(index)
        if index >= len(layer.collections):
            scene.kt_collection_list_index = len(layer.collections) - 1
        return {'FINISHED'}


class LAYER_OT_bake_visibility(Operator):
    """Bakes the driven visibility animation into explicit keyframes on each object."""
    bl_idname = "layer_list.bake_visibility"
    bl_label = "Bake Visibility Animation"
    bl_description = ("For all layers with animated visibility, this creates real keyframes on every object. "
                      "This can be a slow process and will overwrite existing object visibility animation. "
                      "Use this to export your scene or send it to a render farm")
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.scene.kt_layer_manager_handler_active and len(context.scene.kt_layer_list) > 0

    def execute(self, context):
        scene = context.scene
        initial_frame = scene.frame_current
        
        # 1. Find which layers have animated visibility properties
        layers_to_bake = []
        if scene.animation_data and scene.animation_data.action:
            fcurves = scene.animation_data.action.fcurves
            for i, layer_item in enumerate(scene.kt_layer_list):
                vp_fcurve = fcurves.find(f'kt_layer_list[{i}].vis_viewport')
                rd_fcurve = fcurves.find(f'kt_layer_list[{i}].vis_render')
                if vp_fcurve or rd_fcurve:
                    layers_to_bake.append(layer_item)

        if not layers_to_bake:
            self.report({'WARNING'}, "No layers with animated visibility found to bake")
            return {'CANCELLED'}

        # 2. Loop through every frame in the scene's range
        print("Starting visibility bake...")
        for frame in range(scene.frame_start, scene.frame_end + 1):
            scene.frame_set(frame)
            print(f"Baking frame {frame}...")

            for layer_item in layers_to_bake:
                objects_to_update = set()
                for collection_item in layer_item.collections:
                    if collection_item.collection:
                        get_all_objects_recursive(collection_item.collection, objects_to_update)
                
                if not objects_to_update:
                    continue

                is_viewport_hidden = not layer_item.vis_viewport
                is_render_hidden = not layer_item.vis_render

                # 3. For each object, set the value and insert a keyframe
                for obj in objects_to_update:
                    if obj.hide_viewport != is_viewport_hidden:
                        obj.hide_viewport = is_viewport_hidden
                    obj.keyframe_insert(data_path='hide_viewport', frame=frame)
                    
                    if obj.hide_render != is_render_hidden:
                        obj.hide_render = is_render_hidden
                    obj.keyframe_insert(data_path='hide_render', frame=frame)
        
        # 4. Restore the initial frame
        scene.frame_set(initial_frame)
        
        self.report({'INFO'}, f"Bake complete for {len(layers_to_bake)} layer(s).")
        return {'FINISHED'}


class OUTLINER_OT_set_active_holdout(Operator):
    """Recursively sets the active collection and its children as Holdout."""
    bl_idname = "outliner.set_active_holdout_recursive"
    bl_label = "Set Active as Holdout (Recursive)"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.view_layer.active_layer_collection is not None

    def execute(self, context):
        active_lc = context.view_layer.active_layer_collection
        if not active_lc:
            self.report({'ERROR'}, "No active collection selected in the Outliner.")
            return {'CANCELLED'}

        apply_recursive_view_layer_setting(active_lc, 'HOLDOUT')
        self.report({'INFO'}, f"'{active_lc.collection.name}' and children set to Holdout.")
        return {'FINISHED'}


class OUTLINER_OT_set_active_indirect(Operator):
    """Recursively sets the active collection and its children as Indirect Only."""
    bl_idname = "outliner.set_active_indirect_recursive"
    bl_label = "Set Active as Indirect Only (Recursive)"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.view_layer.active_layer_collection is not None

    def execute(self, context):
        active_lc = context.view_layer.active_layer_collection
        if not active_lc:
            self.report({'ERROR'}, "No active collection selected in the Outliner.")
            return {'CANCELLED'}
            
        apply_recursive_view_layer_setting(active_lc, 'INDIRECT')
        self.report({'INFO'}, f"'{active_lc.collection.name}' and children set to Indirect Only.")
        return {'FINISHED'}


class LAYER_OT_toggle_visibility_mode(Operator):
    """Toggles Focus or Solo mode for a custom layer."""
    bl_idname = "layer_list.toggle_visibility_mode"
    bl_label = "Toggle Layer Visibility Mode"
    bl_options = {'REGISTER', 'UNDO'}

    layer_index: IntProperty() # type: ignore
    mode: EnumProperty(items=[('FOCUS', 'Focus', ''), ('SOLO', 'Solo', '')]) # type: ignore

    def execute(self, context):
        scene = context.scene

        # If the clicked mode is already active, turn it off and restore states
        if scene.kt_groups_vis_control_layer_index == self.layer_index and scene.kt_groups_vis_control_mode == self.mode:
            for state in scene.kt_groups_stored_states:
                coll = bpy.data.collections.get(state.name)
                if not coll: continue
                coll.hide_select = state.hide_select
                lc = find_layer_collection(context.view_layer.layer_collection, coll)
                if lc: 
                    lc.hide_viewport = state.hide_viewport

            scene.kt_groups_vis_control_layer_index = -1
            scene.kt_groups_vis_control_mode = 'NONE'
            self.report({'INFO'}, "Visibility restored")
            return {'FINISHED'}

        # Otherwise, activate the mode
        groups_store_states(context)
        target_layer = scene.kt_layer_list[self.layer_index]

        # 1. Get all collections in the layer including descendants
        collections_to_isolate = set()
        for item in target_layer.collections:
            if item.collection:
                get_collection_descendants(item.collection, collections_to_isolate)

        # 2. Build full parent path map
        path_collections = set()
        if collections_to_isolate:
            parent_map = {}
            build_parent_map(context.view_layer.layer_collection, parent_map)

            for coll in collections_to_isolate:
                lc = find_layer_collection(context.view_layer.layer_collection, coll)
                current = lc
                while current:
                    path_collections.add(current.collection)
                    current = parent_map.get(current)

        # 3. Apply the settings recursively
        prop_name = 'hide_select' if self.mode == 'FOCUS' else 'hide_viewport'
        set_property_recursive(context.view_layer.layer_collection, path_collections, prop_name)

        scene.kt_groups_vis_control_layer_index = self.layer_index
        scene.kt_groups_vis_control_mode = self.mode
        self.report({'INFO'}, f"Layer '{target_layer.name}' in {self.mode} mode")
        return {'FINISHED'}
