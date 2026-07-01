import bpy
from bpy.types import PropertyGroup
from bpy.props import StringProperty, PointerProperty, CollectionProperty, EnumProperty, BoolProperty
from ..utils import set_color_recursively, get_all_objects_recursive

def update_layer_color(self, context):
    """
    Update function called when LayerItem.color_tag changes.
    Applies the new color to all collections within this layer item.
    """
    new_color = self.color_tag
    for collection_item in self.collections:
        if collection_item.collection:
            set_color_recursively(collection_item.collection, new_color)
    return None

def update_viewport_visibility(self, context):
    """
    Update function for viewport visibility.
    Recursively sets hide_viewport for all objects in the layer.
    """
    objects_to_update = set()
    for collection_item in self.collections:
        if collection_item.collection:
            get_all_objects_recursive(collection_item.collection, objects_to_update)
    
    is_hidden = not self.vis_viewport
    for obj in objects_to_update:
        if obj.hide_viewport != is_hidden:
            obj.hide_viewport = is_hidden

def update_render_visibility(self, context):
    """
    Update function for render visibility.
    Recursively sets hide_render for all objects in the layer.
    """
    objects_to_update = set()
    for collection_item in self.collections:
        if collection_item.collection:
            get_all_objects_recursive(collection_item.collection, objects_to_update)

    is_hidden = not self.vis_render
    for obj in objects_to_update:
        if obj.hide_render != is_hidden:
            obj.hide_render = is_hidden


class CollectionItem(PropertyGroup):
    """Property group for a collection item within a layer."""
    name: StringProperty(name="Collection Name") # type: ignore
    collection: PointerProperty(type=bpy.types.Collection) # type: ignore


class LayerItem(PropertyGroup):
    """Property group for a layer, containing multiple collections."""
    name: StringProperty(name="Layer Name", default="Layer") # type: ignore

    color_tag: EnumProperty(
        name="Color Tag",
        items=[
            ('NONE', "None", "No color tag", 'NONE', 0),
            ('COLOR_01', "Color 01", "", 'COLLECTION_COLOR_01', 1),
            ('COLOR_02', "Color 02", "", 'COLLECTION_COLOR_02', 2),
            ('COLOR_03', "Color 03", "", 'COLLECTION_COLOR_03', 3),
            ('COLOR_04', "Color 04", "", 'COLLECTION_COLOR_04', 4),
            ('COLOR_05', "Color 05", "", 'COLLECTION_COLOR_05', 5),
            ('COLOR_06', "Color 06", "", 'COLLECTION_COLOR_06', 6),
            ('COLOR_07', "Color 07", "", 'COLLECTION_COLOR_07', 7),
            ('COLOR_08', "Color 08", "", 'COLLECTION_COLOR_08', 8),
        ],
        default='NONE',
        update=update_layer_color
    ) # type: ignore
    
    collections: CollectionProperty(type=CollectionItem) # type: ignore

    vis_viewport: BoolProperty(
        name="Viewport Visibility",
        description="Toggle viewport visibility for all objects in this layer (Animatable).\nWARNING: Overrides existing object visibility animation",
        default=True,
        update=update_viewport_visibility
    ) # type: ignore
    
    vis_render: BoolProperty(
        name="Render Visibility",
        description="Toggle render visibility for all objects in this layer (Animatable).\nWARNING: Overrides existing object visibility animation",
        default=True,
        update=update_render_visibility
    ) # type: ignore


class StoredCollectionState_Groups(PropertyGroup):
    """Stores the name and original selection state of a collection for Groups mode."""
    name: StringProperty() # type: ignore
    hide_select: BoolProperty() # type: ignore
    hide_viewport: BoolProperty() # type: ignore
