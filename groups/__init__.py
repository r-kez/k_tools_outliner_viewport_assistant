import bpy
from bpy.props import CollectionProperty, IntProperty, BoolProperty, EnumProperty
from ..utils import get_all_objects_recursive
from .properties import LayerItem, StoredCollectionState_Groups

def layer_visibility_handler(scene):
    """
    Runs on every frame change. Enforces the visibility state of objects in custom layers.
    """
    if not hasattr(scene, "kt_layer_manager_handler_active") or not scene.kt_layer_manager_handler_active:
        return

    if not hasattr(scene, "kt_layer_list"):
        return

    for layer_item in scene.kt_layer_list:
        objects_to_update = set()
        for collection_item in layer_item.collections:
            if collection_item.collection:
                get_all_objects_recursive(collection_item.collection, objects_to_update)

        if not objects_to_update:
            continue

        is_viewport_hidden = not layer_item.vis_viewport
        is_render_hidden = not layer_item.vis_render

        for obj in objects_to_update:
            if obj.hide_viewport != is_viewport_hidden:
                obj.hide_viewport = is_viewport_hidden
            if obj.hide_render != is_render_hidden:
                obj.hide_render = is_render_hidden

def register():
    bpy.types.Scene.kt_layer_list = CollectionProperty(type=LayerItem)
    bpy.types.Scene.kt_layer_list_index = IntProperty(name="Layer List Index", default=0)
    bpy.types.Scene.kt_collection_list_index = IntProperty(name="Collection List Index", default=0)
    
    bpy.types.Scene.kt_layer_manager_handler_active = BoolProperty(
        name="Enable Animation Control",
        description="Enable the handler that controls animatable visibility. Disable for better performance when not animating visibility",
        default=False
    )
    
    bpy.types.Scene.kt_groups_stored_states = CollectionProperty(type=StoredCollectionState_Groups)
    bpy.types.Scene.kt_groups_vis_control_layer_index = IntProperty(default=-1)
    bpy.types.Scene.kt_groups_vis_control_mode = EnumProperty(
        items=[('NONE', 'None', ''), ('FOCUS', 'Focus', ''), ('SOLO', 'Solo', '')],
        default='NONE'
    )
    
    # Add persistent frame change handler
    bpy.app.handlers.frame_change_post.append(layer_visibility_handler)

def unregister():
    if layer_visibility_handler in bpy.app.handlers.frame_change_post:
        bpy.app.handlers.frame_change_post.remove(layer_visibility_handler)
        
    del bpy.types.Scene.kt_layer_list
    del bpy.types.Scene.kt_layer_list_index
    del bpy.types.Scene.kt_collection_list_index
    del bpy.types.Scene.kt_layer_manager_handler_active
    del bpy.types.Scene.kt_groups_stored_states
    del bpy.types.Scene.kt_groups_vis_control_layer_index
    del bpy.types.Scene.kt_groups_vis_control_mode
