# K-Tools: Outliner & Viewport Assistant — TODO & Analysis

This document contains pending tasks and architectural analysis for the refactoring of the **Coloring** and **Groups** modules of the K-Tools suite.

---

## 1. Coloring Module Refactoring
The current Coloring module randomizes and assigns colors to the `.color` property of objects in designated collections. 

### Pending Tasks / Reformulation Goals:
- [ ] **Native Outliner Color Tags Integration**:
  Evaluate if the module should set the native outliner collection color tags (`collection.color_tag`) as the primary mechanism, instead of or in addition to object viewport colors.
- [ ] **Viewport Shading Setup Automation**:
  When colors are applied, automatically set the 3D Viewport shading mode to `Color: Object` so the colors are visible immediately to the user without manual viewport adjustments.
- [ ] **Material-based / Attribute Coloring (Optional)**:
  Analyze if users need options to assign random viewport materials or geometry node attributes for rendering colors instead of only viewport object colors.
- [ ] **Live Sync**:
  Implement an auto-updating toggle that syncs collection list items when collections are created, renamed, or deleted in the scene, without requiring a manual click on "Refresh".

---

## 2. Groups Module Analysis
The Groups module (formerly the "Collection Helper" addon) is a custom layer/group management system. Here is a breakdown of what it currently does:

### Core Functionality:
1. **Custom Layers (Visibility Groups)**:
   Users create custom "Layers" in the sidebar list. Each Layer contains references to one or more Blender collections.
2. **Recursive View Layer Properties**:
   For each custom layer, users can set specific render types recursively:
   * **Holdout**: Sets all collections in the layer as mask layers (objects are black/transparent in renders).
   * **Indirect Only**: Sets collections to only cast indirect light/shadows (great for shadow catchers).
   * **Default**: Restores standard rendering visibility.
3. **Animatable Visibility & Frame Handler**:
   * It registers two custom animatable properties: `vis_viewport` (viewport visibility) and `vis_render` (render visibility) on each layer.
   * A persistent handler (`frame_change_post`) scans these animated properties on every frame change and drives the viewport/render visibility (`hide_viewport` and `hide_render`) of all objects contained within those collections.
4. **Solo & Focus Isolation Modes**:
   * **Solo**: Hides all other collections except the ones in the active layer.
   * **Focus**: Unlocks selection for objects in the active layer's collections and locks selection (`hide_select = True`) for everything else.
5. **Animation Visibility Baking**:
   Since driven visibility animation on custom property groups won't export to other engines (like FBX, USD) or work on external render farms without the addon installed, the **Bake Visibility Animation** operator keyframes standard object visibility (`hide_viewport` and `hide_render`) frame-by-frame.

### Refactoring & Optimization Tasks:
- [ ] **Performance Audit on Frame Changes**:
  The `layer_visibility_handler` runs on *every single frame change*. In heavy scenes with thousands of objects, recursively fetching objects and setting properties will cause lag. We need to optimize this (e.g., using a lookup cache of objects per layer, and only updating when a layer property actually changes).
- [ ] **Driver-based Alternative**:
  Investigate if setting up native Blender animation drivers between layer properties and collection/object visibility is more performant than a frame-change script handler.
- [ ] **Bake Operator Robustness**:
  Ensure the baking process does not crash when objects are in hidden view layers or have locked animation tracks.
