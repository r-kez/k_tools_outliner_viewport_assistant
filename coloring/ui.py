import bpy
from bpy.types import UIList, Panel

class KT_COLLECTION_UL_list(UIList):
    """UIList for displaying collections and their assigned colors"""
    def draw_item(self, context, layout, data, item, icon, active_data, active_property, index):
        collection = item.name
        color = item.color

        if self.layout_type in {'DEFAULT', 'COMPACT'}:
            split = layout.split(factor=0.3)
            split.prop(item, "color", text="")
            split.label(text=collection)
        elif self.layout_type in {'GRID'}:
            layout.alignment = 'CENTER'
            layout.prop(item, "color", text="")
            layout.label(text=collection)

class KT_OBJECT_PT_list_collections_panel(Panel):
    bl_label = "Coloring"
    bl_idname = "KT_OBJECT_PT_list_collections_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_parent_id = "VIEW3D_PT_k_tools_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        self.layout.label(text="", icon="COLOR")

    def draw(self, context):
        layout = self.layout
        wm = context.window_manager

        col = layout.column(align=True)

        # Checkbox for parent collections only
        row = col.row()
        row.prop(wm, "show_parent_collections_only", text="Parent Collections Only")
        
        col.separator()

        row = col.row(align=True)
        row.scale_y = 1.2
        row.operator("kt_collection_list.refresh", text="Refresh", icon='FILE_REFRESH')
        row.operator("kt_collection_list.randomize_colors", text="Randomize", icon='EVENT_R')
        
        row = col.row(align=True)
        row.scale_y = 1.1
        row.operator("kt_collection_list.apply_color_to_objects", text="Apply Colors to Objects", icon='CHECKMARK')

        # Label showing list status
        mode_text = "Parent Collections" if wm.show_parent_collections_only else "All Collections"
        row = layout.row()
        row.label(text=f"{mode_text} ({len(wm.collection_list)})", icon='OUTLINER_COLLECTION')
        
        layout.template_list("KT_COLLECTION_UL_list", "", wm, "collection_list", wm, "collection_list_index")
