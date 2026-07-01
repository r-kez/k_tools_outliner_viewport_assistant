import bpy
from bpy.types import PropertyGroup
from bpy.props import StringProperty, FloatVectorProperty, CollectionProperty, IntProperty, BoolProperty

def update_list(self, context):
    try:
        bpy.ops.kt_collection_list.refresh()
    except Exception:
        pass

class KT_CollectionListItem(PropertyGroup):
    name: StringProperty(name="Collection Name") # type: ignore
    
    color: FloatVectorProperty(
        name="Color",
        subtype='COLOR',
        size=4,
        default=(1.0, 1.0, 1.0, 1.0),
        min=0.0, max=1.0,
        description="Color for the collection"
    ) # type: ignore

def register():
    bpy.types.WindowManager.collection_list = CollectionProperty(type=KT_CollectionListItem)
    bpy.types.WindowManager.collection_list_index = IntProperty(name="Index", default=0)
    bpy.types.WindowManager.selected_collection_colors = CollectionProperty(type=KT_CollectionListItem)
    
    bpy.types.WindowManager.show_parent_collections_only = BoolProperty(
        name="Parent Collections Only",
        description="Show only parent collections (children will inherit parent colors)",
        default=False,
        update=update_list
    )

def unregister():
    del bpy.types.WindowManager.collection_list
    del bpy.types.WindowManager.collection_list_index
    del bpy.types.WindowManager.selected_collection_colors
    del bpy.types.WindowManager.show_parent_collections_only
