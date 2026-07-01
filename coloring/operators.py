import bpy
import random
from bpy.types import Operator
from ..utils import (
    get_scene_collections,
    get_parent_collections_only,
    find_parent_collection,
    random_color
)

class KT_COLLECTION_OT_refresh(Operator):
    """Refresh the list of collections"""
    bl_idname = "kt_collection_list.refresh"
    bl_label = "Refresh Collections"

    def execute(self, context):
        wm = context.window_manager
        
        current_colors = {item.name: item.color[:] for item in wm.collection_list}
        wm.collection_list.clear()
        
        # Check if we should only show parent collections
        if wm.show_parent_collections_only:
            scene_collections = get_parent_collections_only()
        else:
            scene_collections = get_scene_collections()

        for collection in scene_collections:
            # Skip the main scene collection
            if collection == context.scene.collection:
                continue
            
            item = wm.collection_list.add()
            item.name = collection.name

            if collection.objects:
                obj = collection.objects[0]
                item.color = obj.color[:]
            elif collection.name in current_colors:
                item.color = current_colors[collection.name]
            else:
                item.color = random_color()

        return {'FINISHED'}

class KT_COLLECTION_OT_apply_color_to_objects(Operator):
    """Apply selected color to all objects in the selected collection"""
    bl_idname = "kt_collection_list.apply_color_to_objects"
    bl_label = "Apply Color to Objects"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        wm = context.window_manager
        collection_items = wm.collection_list

        selected_colors = []

        for area in context.screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                if hasattr(space, 'shading'):
                    space.shading.color_type = 'OBJECT'

        # If parent collections only is active, apply color to children recursively
        if wm.show_parent_collections_only:
            self.apply_colors_parent_mode(collection_items, selected_colors)
        else:
            self.apply_colors_normal_mode(collection_items, selected_colors)

        wm.selected_collection_colors.clear()
        for name, color in selected_colors:
            item = wm.selected_collection_colors.add()
            item.name = name
            item.color = color

        return {'FINISHED'}
    
    def apply_colors_normal_mode(self, collection_items, selected_colors):
        """Applies colors in normal mode (each collection individually)"""
        scene_collections = get_scene_collections()
        
        for collection_item in collection_items:
            collection_name = collection_item.name
            color = collection_item.color[:]

            collection = bpy.data.collections.get(collection_name)
            if collection and collection in scene_collections:
                for obj in collection.objects:
                    obj.color = color
                selected_colors.append((collection_name, color))
    
    def apply_colors_parent_mode(self, collection_items, selected_colors):
        """Applies colors in parent mode (parent and all its children get the same color)"""
        all_scene_collections = get_scene_collections()
        
        for collection_item in collection_items:
            parent_collection_name = collection_item.name
            color = collection_item.color[:]

            parent_collection = bpy.data.collections.get(parent_collection_name)
            if parent_collection and parent_collection in all_scene_collections:
                # Apply color to the parent collection
                for obj in parent_collection.objects:
                    obj.color = color
                selected_colors.append((parent_collection_name, color))
                
                # Recursively apply color to children collections
                self.apply_color_to_children(parent_collection, color, selected_colors)
    
    def apply_color_to_children(self, collection, color, selected_colors):
        """Recursively applies color to all child collections"""
        for child in collection.children:
            for obj in child.objects:
                obj.color = color
            selected_colors.append((child.name, color))
            
            if child.children:
                self.apply_color_to_children(child, color, selected_colors)

class KT_COLLECTION_OT_randomize_colors(Operator):
    """Randomize colors for all collections"""
    bl_idname = "kt_collection_list.randomize_colors"
    bl_label = "Randomize Colors"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        wm = context.window_manager
        for item in wm.collection_list:
            item.color = (random.random(), random.random(), random.random(), 1.0)

        bpy.ops.kt_collection_list.apply_color_to_objects()

        return {'FINISHED'}
