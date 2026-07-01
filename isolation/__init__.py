import bpy
import atexit
from bpy.types import PropertyGroup
from bpy.props import (
    StringProperty,
    IntProperty,
    CollectionProperty,
    BoolProperty,
    FloatVectorProperty,
    BoolVectorProperty,
)
from bpy.app.handlers import persistent
from ..utils import (
    reset_theme_colors,
    on_event_reset_colors,
    timer_reset_colors,
)
from .ui import draw_isolate_buttons, invalidate_cache

class StoredCollectionState_Isolated(PropertyGroup):
    """Stores the name and original selection state of a collection."""
    name: StringProperty() # type: ignore
    hide_select: BoolProperty() # type: ignore
    hide_viewport: BoolProperty() # type: ignore

class StoredObjectState_Isolated(PropertyGroup):
    """Stores the name and original selection/visibility state of an object."""
    name: StringProperty() # type: ignore
    hide_select: BoolProperty() # type: ignore
    hide_viewport: BoolProperty() # type: ignore

class IsolatedCollection_Item(PropertyGroup):
    """Tracks isolated collections by name."""
    name: StringProperty() # type: ignore


@persistent
def invalidate_cache_on_depsgraph_update(scene, depsgraph):
    """Invalidates the count cache when objects or collections change."""
    for update in depsgraph.updates:
        if isinstance(update.id, (bpy.types.Object, bpy.types.Collection)):
            invalidate_cache()
            break


@persistent
def invalidate_cache_on_load(dummy):
    """Invalidates cache on loading a file."""
    invalidate_cache()


def register():
    # Collection isolation properties
    bpy.types.Scene.kt_isolate_selection_active = BoolProperty(default=False)
    bpy.types.Scene.kt_isolate_viewport_active = BoolProperty(default=False)
    bpy.types.Scene.kt_stored_collection_states = CollectionProperty(type=StoredCollectionState_Isolated)
    bpy.types.Scene.kt_stored_object_states = CollectionProperty(type=StoredObjectState_Isolated)
    bpy.types.Scene.kt_isolated_collections = CollectionProperty(type=IsolatedCollection_Item)

    bpy.types.Scene.kt_stored_header_color = FloatVectorProperty(
        name="Stored Outliner Header Color",
        size=4 # RGBA
    )    
    bpy.types.Scene.kt_stored_header_title_color = FloatVectorProperty(
        name="Stored Header Title Color", 
        size=3) # RGB
    bpy.types.Scene.kt_stored_header_text_color = FloatVectorProperty(
        name="Stored Header Text Color", 
        size=3) # RGB

    # Object type isolation properties
    bpy.types.Scene.k_tools_isolated_types = BoolVectorProperty(
        name="K-Tools Isolated Types",
        description="Track which object types are isolated for visibility",
        size=18,
        default=[False] * 18
    )
    bpy.types.Scene.k_tools_isolated_selectability = BoolVectorProperty(
        name="K-Tools Isolated Selectability",
        description="Track which object types are isolated for selectability",
        size=18,
        default=[False] * 18
    )

    # Handlers for collection colors and cache invalidation
    bpy.app.handlers.load_post.append(on_event_reset_colors)
    bpy.app.handlers.load_post.append(invalidate_cache_on_load)
    bpy.app.handlers.depsgraph_update_post.append(invalidate_cache_on_depsgraph_update)
    
    # Register a function to run just before Blender quits
    atexit.register(reset_theme_colors)

    # Append the buttons to the Outliner header
    bpy.types.OUTLINER_HT_header.append(draw_isolate_buttons)


def unregister():
    # Remove the buttons from the Outliner header safely
    try:
        bpy.types.OUTLINER_HT_header.remove(draw_isolate_buttons)
    except Exception:
        pass
    
    # Remove handlers
    if on_event_reset_colors in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(on_event_reset_colors)
    if invalidate_cache_on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(invalidate_cache_on_load)
    if invalidate_cache_on_depsgraph_update in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(invalidate_cache_on_depsgraph_update)
        
    # Unregister theme reset timer if running
    if bpy.app.timers.is_registered(timer_reset_colors):
        bpy.app.timers.unregister(timer_reset_colors)

    # Delete registered scene properties
    del bpy.types.Scene.kt_isolate_selection_active
    del bpy.types.Scene.kt_isolate_viewport_active
    del bpy.types.Scene.kt_stored_collection_states
    del bpy.types.Scene.kt_stored_object_states
    del bpy.types.Scene.kt_isolated_collections
    del bpy.types.Scene.kt_stored_header_color
    del bpy.types.Scene.kt_stored_header_title_color
    del bpy.types.Scene.kt_stored_header_text_color
    
    if hasattr(bpy.types.Scene, "k_tools_isolated_types"):
        del bpy.types.Scene.k_tools_isolated_types
    if hasattr(bpy.types.Scene, "k_tools_isolated_selectability"):
        del bpy.types.Scene.k_tools_isolated_selectability
