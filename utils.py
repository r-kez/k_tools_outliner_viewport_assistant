import bpy
import random
from bpy.app.handlers import persistent

# --- Collection Traversal & Mapping Helpers ---

def find_layer_collection(layer_collection, collection):
    """
    Finds the LayerCollection corresponding to a given Collection
    in the hierarchy starting from layer_collection.
    """
    if layer_collection.collection == collection:
        return layer_collection
    for child in layer_collection.children:
        found = find_layer_collection(child, collection)
        if found:
            return found
    return None

def build_layer_collection_map(layer_collection, lc_map):
    """
    Recursively builds a dictionary mapping Collections to their corresponding LayerCollection.
    """
    if layer_collection.collection:
        lc_map[layer_collection.collection] = layer_collection
    for child in layer_collection.children:
        build_layer_collection_map(child, lc_map)

def find_path_to_layer_collection(current_lc, target_lc, path):
    """
    Finds the path of LayerCollections from current_lc to target_lc,
    appending them to the path list in reverse order (target to root).
    """
    if current_lc == target_lc:
        path.append(current_lc)
        return True
    for child in current_lc.children:
        if find_path_to_layer_collection(child, target_lc, path):
            path.append(current_lc)
            return True
    return False

def build_exclude_map(layer_collection, exclude_map):
    """
    Recursively builds a dictionary mapping Collections to their LayerCollection exclude status.
    """
    if layer_collection.collection:
        exclude_map[layer_collection.collection] = layer_collection.exclude
    for child in layer_collection.children:
        build_exclude_map(child, exclude_map)

def get_collection_descendants(collection, descendant_set):
    """
    Recursively gets a collection and all its children and adds them
    to the provided set.
    """
    descendant_set.add(collection)
    for child in collection.children:
        get_collection_descendants(child, descendant_set)

def build_parent_map(layer_collection, parent_map):
    """
    Recursively builds a dictionary mapping child LayerCollections to their parent.
    """
    for child in layer_collection.children:
        parent_map[child] = layer_collection
        build_parent_map(child, parent_map)

def get_all_objects_recursive(collection, objects_set):
    """
    Recursively collects all objects from a collection and its children
    into a provided set to avoid duplicates.
    """
    for obj in collection.objects:
        objects_set.add(obj)
    for child in collection.children:
        get_all_objects_recursive(child, objects_set)

def store_states(context):
    """
    Saves the current selection and viewport state of all collections and objects directly in the Master Collection.
    """
    scene = context.scene
    scene.kt_stored_collection_states.clear()
    scene.kt_stored_object_states.clear()
    
    # Pre-build a map of collection -> layer_collection for O(1) lookups
    lc_map = {}
    build_layer_collection_map(context.view_layer.layer_collection, lc_map)
    
    # Store collection states
    for coll in bpy.data.collections:
        item = scene.kt_stored_collection_states.add()
        item.name = coll.name
        item.hide_select = coll.hide_select
        
        lc = lc_map.get(coll)
        if lc:
            item.hide_viewport = lc.hide_viewport

    # Store state of objects directly in the Master Collection (root level)
    for obj in context.scene.collection.objects:
        item = scene.kt_stored_object_states.add()
        item.name = obj.name
        item.hide_select = obj.hide_select
        # Use hide_get() for viewport visibility as obj.hide_viewport is read-only
        try:
            item.hide_viewport = obj.hide_get()
        except RuntimeError:
            item.hide_viewport = False

# --- Collection Querying Helpers ---

def get_scene_collections(collection=None, scene_collections=None):
    """Recursively get all collections that are in the current scene"""
    if scene_collections is None:
        scene_collections = set()
    
    if collection is None:
        collection = bpy.context.scene.collection
    
    scene_collections.add(collection)
    
    for child in collection.children:
        get_scene_collections(child, scene_collections)
    
    return scene_collections

def get_parent_collections_only(collection=None, parent_collections=None):
    """Get only parent collections (collections that have children or are direct children of scene collection)"""
    if parent_collections is None:
        parent_collections = set()
    
    if collection is None:
        collection = bpy.context.scene.collection
    
    # Add collections that are direct children of the scene collection
    for child in collection.children:
        parent_collections.add(child)
        # Recursively process children, but only add if they have their own children
        get_parent_collections_with_children(child, parent_collections)
    
    return parent_collections

def get_parent_collections_with_children(collection, parent_collections):
    """Adds collections that have children of their own"""
    if collection.children:
        for child in collection.children:
            get_parent_collections_with_children(child, parent_collections)

def find_parent_collection(target_collection, scene_collection=None):
    """Finds the closest parent collection of a specific collection"""
    if scene_collection is None:
        scene_collection = bpy.context.scene.collection
    
    # If target_collection is a direct child of the scene collection, it is its own parent
    if target_collection in scene_collection.children:
        return target_collection
    
    # Search recursively
    def search_in_collection(current_collection, target):
        for child in current_collection.children:
            if child == target:
                return current_collection
            if child.children:
                found = search_in_collection(child, target)
                if found:
                    return found
        return None
    
    # Search first level children
    for first_level_child in scene_collection.children:
        if target_collection == first_level_child:
            return first_level_child
        found = search_in_collection(first_level_child, target_collection)
        if found:
            return first_level_child
    
    return None

# --- Viewport Shading & Color Helpers ---

def random_color():
    """Generates a random color (RGBA)"""
    return (random.random(), random.random(), random.random(), 1.0)

def set_color_recursively(collection, color_tag):
    """
    Applies a collection color tag to a collection and all of its children, recursively.
    """
    if not collection:
        return
    collection.color_tag = color_tag
    for child in collection.children:
        set_color_recursively(child, color_tag)

# --- Outliner Header Theme Alert Logic ---

_original_theme_colors = {}

def reset_theme_colors():
    """
    Restores the outliner theme colors from the global variable if they were stored,
    or falls back to matching the 3D viewport header if it got stuck in the red isolate state.
    """
    try:
        theme = bpy.context.preferences.themes[0]
        space_theme = theme.outliner.space
        
        # Check if we have the stored original color
        if _original_theme_colors and "header" in _original_theme_colors:
            space_theme.header = _original_theme_colors["header"]
            _original_theme_colors.clear()
        else:
            # If no stored color, but it is currently set to the red isolate color, restore it
            is_red = (
                abs(space_theme.header[0] - 0.8) < 0.05 and
                abs(space_theme.header[1] - 0.2) < 0.05 and
                abs(space_theme.header[2] - 0.1) < 0.05
            )
            if is_red:
                space_theme.header = theme.view_3d.space.header[:]

        # Force redrawing all window areas
        if bpy.context.window_manager:
            for window in bpy.context.window_manager.windows:
                for area in window.screen.areas:
                    area.tag_redraw()
    except Exception as e:
        print(f"Error while resetting theme colors: {e}")

@persistent
def timer_reset_colors():
    """
    Timer function to safely execute resetting the theme color
    when the context is fully initialized.
    """
    reset_theme_colors()
    return None

@persistent
def on_event_reset_colors(dummy):
    """
    Handler function that is not cleared on file load.
    Registers a persistent timer to execute the reset on the next tick.
    """
    if not bpy.app.timers.is_registered(timer_reset_colors):
        bpy.app.timers.register(timer_reset_colors, persistent=True)
