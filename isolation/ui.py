import bpy
from .operators import (
    TYPE_INDICES,
    VIEW3D_OT_toggle_object_type,
    VIEW3D_OT_select_object_type,
    VIEW3D_OT_toggle_object_selectability,
    get_object_special_type
)
from ..utils import build_exclude_map

# Shared object type definitions with labels and icons
OBJECT_TYPES = [
    ('mesh', 'Meshes', 'MESH_DATA'),
    ('curve', 'Curves', 'CURVE_DATA'),
    ('surface', 'Surfaces', 'SURFACE_DATA'),
    ('meta', 'Meta Ball', 'META_DATA'),
    ('font', 'Text', 'FONT_DATA'),
    ('curves', 'Hair Curves', 'CURVES_DATA'),
    ('pointcloud', 'Point Cloud', 'POINTCLOUD_DATA'),
    ('volume', 'Volume', 'VOLUME_DATA'),
    ('grease_pencil', 'Grease Pencil', 'GREASEPENCIL'),
    ('armature', 'Armatures', 'ARMATURE_DATA'),
    ('lattice', 'Lattices', 'LATTICE_DATA'),
    ('empty', 'Empties', 'EMPTY_DATA'),
    ('light', 'Lights', 'LIGHT_DATA'),
    ('light_probe', 'Light Probes', 'LIGHTPROBE_CUBEMAP'),
    ('camera', 'Cameras', 'CAMERA_DATA'),
    ('speaker', 'Speakers', 'SPEAKER'),
    ('collection_instance', 'Collection Instances', 'OUTLINER_OB_GROUP_INSTANCE'),
    ('linked', 'Linked Objects', 'LINK_BLEND'),
]

# Cache global for object counting
_cached_counts = {}
_cache_valid = False

def invalidate_cache():
    """Invalidates the count cache."""
    global _cache_valid
    _cache_valid = False

def count_scene_objects_cached(scene, view_layer):
    """Cached version of object counting."""
    global _cached_counts, _cache_valid
    
    if _cache_valid and scene.name in _cached_counts:
        return _cached_counts[scene.name]
    
    type_counts = count_scene_objects(scene, view_layer)
    _cached_counts[scene.name] = type_counts
    _cache_valid = True
    
    return type_counts

def count_scene_objects(scene, view_layer):
    """Count objects in the scene by type, including special types (instances and linked)."""
    type_counts = {obj_type: 0 for obj_type in TYPE_INDICES}
    
    exclude_map = {}
    build_exclude_map(view_layer.layer_collection, exclude_map)
    
    for obj in scene.objects:
        if obj.hide_viewport:
            continue
        
        is_excluded = False
        if obj.users_collection:
            is_excluded = True
            for collection in obj.users_collection:
                if not exclude_map.get(collection, True):
                    is_excluded = False
                    break
        
        if is_excluded:
            continue
        
        special_type = get_object_special_type(obj)
        if special_type and special_type in type_counts:
            type_counts[special_type] += 1
            continue
        
        obj_type = obj.type.lower()
        if obj_type in type_counts:
            type_counts[obj_type] += 1
            
    return type_counts

def draw_object_type_buttons(layout, scene, type_counts):
    """Draw buttons for each object type with visibility and selectability controls."""
    grid_flow = layout.grid_flow(row_major=True, columns=1, even_columns=True, align=False)

    for obj_type, label, icon in OBJECT_TYPES:
        count = type_counts.get(obj_type, 0)
        if count == 0:
            continue

        row = grid_flow.row(align=True)
        type_index = TYPE_INDICES[obj_type]
        is_isolated = scene.k_tools_isolated_types[type_index]
        is_selectability_isolated = scene.k_tools_isolated_selectability[type_index]

        # First column: Visibility toggle button
        col = row.column(align=True)
        op = col.operator(VIEW3D_OT_toggle_object_type.bl_idname,
                        text=f"{label} ({count})",
                        icon=icon,
                        depress=is_isolated)
        op.object_type = obj_type

        # Second column: Selectability toggle button
        col = row.column(align=True)
        other_types_active = any(scene.k_tools_isolated_selectability[i] for i in range(len(TYPE_INDICES)) if i != type_index)
        select_icon = "RESTRICT_SELECT_OFF" if not other_types_active or is_selectability_isolated else "RESTRICT_SELECT_ON"
        op = col.operator(VIEW3D_OT_toggle_object_selectability.bl_idname,
                        text="",
                        icon=select_icon,
                        depress=is_selectability_isolated)
        op.object_type = obj_type

def draw_selection_controls(layout, scene, type_counts):
    """Draw selection controls for isolated object types."""
    isolated_count = sum(scene.k_tools_isolated_types)
    if isolated_count == 0:
        return

    layout.separator()
    layout.label(text="Selection Controls:", icon="RESTRICT_SELECT_OFF")

    for obj_type, label, icon in OBJECT_TYPES:
        count = type_counts.get(obj_type, 0)
        if count == 0:
            continue

        type_index = TYPE_INDICES[obj_type]
        if not scene.k_tools_isolated_types[type_index]:
            continue

        row = layout.row(align=True)
        row.label(text=f"{label}:", icon=icon)

        # Select button
        op = row.operator(VIEW3D_OT_select_object_type.bl_idname, text="Select All")
        op.object_type = obj_type
        op.action = 'SELECT'

        # Deselect button
        op = row.operator(VIEW3D_OT_select_object_type.bl_idname, text="Deselect All")
        op.object_type = obj_type
        op.action = 'DESELECT'

class VIEW3D_PT_isolate_assistant(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_label = "Isolation"
    bl_idname = "VIEW3D_PT_isolate_assistant"
    bl_parent_id = "VIEW3D_PT_k_tools_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        self.layout.label(text="", icon="VIS_SEL_11")

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        view_layer = context.view_layer

        # SECTION 1: Collection Isolation
        box = layout.box()
        box.label(text="Collection Isolation", icon="OUTLINER")
        
        active_lc = view_layer.active_layer_collection
        coll_name = active_lc.collection.name if active_lc else "None"
        
        row = box.row(align=True)
        row.scale_y = 1.2
        # Selection Isolation Button
        op_select = row.operator(
            "outliner.isolate_collection_toggle",
            text="Selection",
            icon="RESTRICT_SELECT_OFF",
            depress=scene.kt_isolate_selection_active
        )
        if op_select:
            op_select.isolate_mode = 'SELECTION'

        # Viewport Isolation Button
        op_view = row.operator(
            "outliner.isolate_collection_toggle",
            text="Viewport",
            icon="HIDE_OFF",
            depress=scene.kt_isolate_viewport_active
        )
        if op_view:
            op_view.isolate_mode = 'VIEWPORT'
        
        if scene.kt_isolate_selection_active or scene.kt_isolate_viewport_active:
            num_isolated = len(scene.kt_isolated_collections)
            if num_isolated == 1:
                coll_desc = scene.kt_isolated_collections[0].name
                box.label(text=f"Isolating: {coll_desc}", icon="CHECKBOX_HLT")
            else:
                box.label(text=f"Isolating: {num_isolated} collections", icon="CHECKBOX_HLT")
            
            row_edit = box.row(align=True)
            row_edit.operator("outliner.isolate_collection_add", text="Add Selected", icon="ADD")
            row_edit.operator("outliner.isolate_collection_remove", text="Remove Selected", icon="REMOVE")
        else:
            box.label(text=f"Selected: {coll_name}", icon="INFO")

        # SECTION 2: Object Type Isolation
        box = layout.box()
        box.label(text="Object Type Isolation", icon="OUTLINER_OB_MESH")
        
        # Global visibility controls
        row = box.row(align=True)
        row.operator(VIEW3D_OT_toggle_object_type.bl_idname, text="Show All", icon="HIDE_OFF").object_type = 'show_all'
        row.operator(VIEW3D_OT_toggle_object_type.bl_idname, text="Hide All", icon="HIDE_ON").object_type = 'hide_all'

        # Quick selectability control
        row = box.row(align=True)
        row.operator(VIEW3D_OT_toggle_object_selectability.bl_idname,
                    text="All Selectable",
                    icon="RESTRICT_SELECT_OFF").object_type = 'all'

        # Object type controls
        box.separator()
        type_counts = count_scene_objects_cached(scene, view_layer)
        draw_object_type_buttons(box, scene, type_counts)

        # Selection controls for isolated types
        draw_selection_controls(box, scene, type_counts)

def draw_isolate_buttons(self, context):
    """Draws the isolate buttons in the Outliner header."""
    layout = self.layout
    scene = context.scene

    row = layout.row(align=True)
    row.scale_x = 1.2

    # Button for Selection Isolation
    op_select = row.operator(
        "outliner.isolate_collection_toggle",
        text="",
        icon='RESTRICT_SELECT_OFF',
        depress=scene.kt_isolate_selection_active
    )
    if op_select:
        op_select.isolate_mode = 'SELECTION'

    # Button for Viewport Isolation
    op_view = row.operator(
        "outliner.isolate_collection_toggle",
        text="",
        icon='HIDE_OFF',
        depress=scene.kt_isolate_viewport_active
    )
    if op_view:
        op_view.isolate_mode = 'VIEWPORT'
