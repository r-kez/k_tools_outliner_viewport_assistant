# K-Tools: Isolate Assistant — User Guide

Welcome to the user guide for the **Isolate Assistant** module, part of the **K-Tools: Outliner & Viewport Assistant** suite. This module helps you declutter your workspace, isolate collections you are working on, and toggle visibility or selectability of objects by type.

---

## 1. Getting Started
You can find the **Isolation** section inside the 3D Viewport sidebar (press **N** on your keyboard and click the **K-Tools** tab). Expand the **Isolation** panel to access its controls.

---

## 2. Collection Isolation
Collection Isolation lets you temporarily hide or lock selection on the rest of the scene so you can focus entirely on specific branches.

### Isolation Modes:
1. **Selection Mode**: Locks selection (`hide_select = True`) for all collections except the isolated ones. This is ideal when you want to see the whole scene but only select and modify objects in specific collections.
2. **Viewport Mode**: Temporarily hides all collections except the isolated ones from the viewport.

### How to Isolate a Collection:
* Select one or more collections in the Outliner.
* Press the **Selection** or **Viewport** button in the Isolation panel.
* Alternatively, click the quick-access selection/visibility buttons directly in the **Outliner Header**.

> [!NOTE]
> When Collection Isolation is active, the Outliner header turns **orange/red** as a visual alert to remind you that your scene is currently filtered.

### Modifying the Isolation Set:
While isolating, you can dynamically adjust your isolated set:
* **Add Selected**: Select another collection in the outliner and click this button to add it to the active isolation.
* **Remove Selected**: Select one of your isolated collections in the outliner and click this button to remove it. If you remove all collections, isolation automatically disables.

---

## 3. Object Type Isolation
The Object Type Isolation section lets you quickly control visibility and selection rights for different object categories in the current 3D viewport.

### Toggle Visibility:
* Click any object type button (e.g., **Meshes**, **Lights**, **Cameras**) to toggle its visibility.
* Use the **Show All** and **Hide All** buttons at the top to clear filters instantly.

> [!TIP]
> Special categories like **Collection Instances** and **Linked Objects** are handled separately, allowing you to isolate linked references and group instances independently from standard objects.

### Toggle Selectability:
* Every object type has a selection toggle icon (mouse cursor icon) next to it.
* Click the selection icon next to an object type to make only that type selectable in the viewport.
* Click **All Selectable** to restore default selection behaviour.

### Selection Controls:
When one or more object types are isolated, a **Selection Controls** section appears at the bottom. Use it to:
* **Select All**: Select all visible objects of that specific type.
* **Deselect All**: Deselect all objects of that specific type.

---

## 4. Frequently Asked Questions (FAQ)

> [!IMPORTANT]
> **What happens if I close my Blender file or Blender crashes while isolated?**
>
> Don't worry! The addon includes safety handlers that automatically restore your original collection states and reset the Outliner header theme colors when you load a file, close Blender, or disable the isolation buttons.
