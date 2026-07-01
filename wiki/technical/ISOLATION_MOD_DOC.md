# K-Tools: Isolate Assistant — Technical Documentation

This document provides a technical overview of the architecture, state management, operator registry, and performance optimizations implemented in the **K-Tools: Isolate Assistant** addon for Blender (4.2+).

---

## 1. Architecture & Module Structure

The addon is structured modularly:
* **`__init__.py`**: Entry point for register/unregister logic, definition of persistent property groups, scene property declarations, and Blender header/handler appends.
* **`utils.py`**: Common utilities for searching layer collections, saving/restoring visibility states, and restoring UI theme colors upon document loading or application exit.
* **`operators/`**
  * `isolate_coll.py`: Logic and operators for isolating collections (`SELECTION` or `VIEWPORT` mode) and managing the active isolation set (adding/removing collections dynamically).
  * `isolate_type.py`: Logic and operators for viewport visibility, selectability isolation, and selection actions grouped by object category/type.
* **`ui/`**
  * `main_panel.py`: Definition of the "Isolate Assistant" panel in the 3D Viewport sidebar (`K-Tools` category) and the cached object counting logic.

---

## 2. Collection Isolation Workflow & State Management

Collection isolation allows users to focus on a subset of collections by hiding or locking selection on the rest of the scene.

### A. State Storage & Restoration
When isolation is activated, the addon calls `store_states()` to snapshot the visibility/selection states of all collections and root-level objects:
* **Collections**: Original `hide_select` and `hide_viewport` states are stored inside `context.scene.kt_stored_collection_states`.
* **Root Objects**: Visibility of objects directly attached to the Master Collection (`context.scene.collection.objects`) is snapshotted using `obj.hide_get()` and stored in `context.scene.kt_stored_object_states`.
* When isolation is deactivated, these collections and objects are reverted to their stored states.

### B. Multi-Collection Isolation
The addon supports isolating multiple collections simultaneously:
* Isolated collections are tracked by name in `context.scene.kt_isolated_collections`.
* Operators `outliner.isolate_collection_add` and `outliner.isolate_collection_remove` update this collection property and trigger a recalculation via `reapply_active_isolations()`.
* If all collections are removed, the addon automatically disables isolation and restores the scene's original state.

### C. Visual Indication (Theme Customization)
To warn the user that they are working in an isolated state, the Outliner header color is dynamically set to a distinctive red/orange color:
```python
theme = context.preferences.themes[0].outliner.space
theme.header = (0.8, 0.2, 0.1, 0.7)
```
To prevent this custom theme color from persisting permanently (e.g. if Blender crashes, exits, or loads another file), the addon registers multiple safety guards:
1. **`atexit.register(reset_theme_colors)`**: Safely resets the color to standard theme values on application quit.
2. **`load_post` Handler (`on_event_reset_colors`)**: Automatically registers a persistent timer to revert outliner colors on next tick after a new Blender file is opened.

---

## 3. Object Type Isolation & Caching Strategy

The Object Type Isolation system enables granular viewport filtering and selectability locking based on object categories.

### A. Special Types
In addition to standard Blender object types (Mesh, Curve, Armature, etc.), the addon handles two special categories:
* **Collection Instances**: Any empty object serving as a collection instance (`obj.instance_type == 'COLLECTION'`).
* **Linked Objects**: Any object linked from an external library (`obj.library is not None`).

These special types take precedence over standard type categories during isolation sweeps.

### B. Caching & Performance Optimization
Counting all objects in a complex scene every redraw frame is computationally expensive. The addon optimizes this by utilizing a count cache:
* Count data is cached in a module-level variable `_cached_counts`.
* Cache invalidation (`invalidate_cache()`) is triggered dynamically by subscribing to:
  * **`depsgraph_update_post`**: Listens for viewport edits, additions, or deletions of `bpy.types.Object` and `bpy.types.Collection`.
  * **`load_post`**: Clears the cache whenever a new file is loaded.

---

## 4. Register & Properties Directory

### Scene Properties
The following properties are registered on `bpy.types.Scene`:
| Property | Type | Description |
| :--- | :--- | :--- |
| `kt_isolate_selection_active` | `BoolProperty` | True if selection isolation is currently active. |
| `kt_isolate_viewport_active` | `BoolProperty` | True if viewport isolation is currently active. |
| `kt_stored_collection_states` | `CollectionProperty` | Stores list of snapshotted collection states. |
| `kt_stored_object_states` | `CollectionProperty` | Stores list of snapshotted root-level object states. |
| `kt_isolated_collections` | `CollectionProperty` | Stores list of names of currently isolated collections. |
| `kt_stored_header_color` | `FloatVectorProperty` | Stored Outliner header color (RGBA). |
| `k_tools_isolated_types` | `BoolVectorProperty` | Array of 18 booleans tracking active viewport isolation states. |
| `k_tools_isolated_selectability` | `BoolVectorProperty` | Array of 18 booleans tracking selectability lock states. |

### Operators List
| Operator Identifier | Class Name | Description |
| :--- | :--- | :--- |
| `outliner.isolate_collection_toggle` | `OUTLINER_OT_isolate_collection_toggle` | Toggles isolation (Viewport or Selection) for the selected collection. |
| `outliner.isolate_collection_add` | `OUTLINER_OT_isolate_collection_add` | Adds the selected collection in the Outliner to the active isolation set. |
| `outliner.isolate_collection_remove` | `OUTLINER_OT_isolate_collection_remove` | Removes the selected collection from the active isolation set. |
| `view3d.toggle_object_type` | `VIEW3D_OT_toggle_object_type` | Filters/isolates visibility of the selected object type in the 3D Viewport. |
| `view3d.toggle_object_selectability`| `VIEW3D_OT_toggle_object_selectability`| Filters/isolates selectability of the selected object type in the 3D Viewport. |
| `view3d.select_object_type` | `VIEW3D_OT_select_object_type` | Batch selects, deselects, or toggles selection for a given object type. |
