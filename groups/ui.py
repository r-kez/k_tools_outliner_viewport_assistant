import bpy
from bpy.types import UIList, Panel
from .operators import get_layer_mode, LAYER_OT_set_view_layer_mode, LAYER_OT_toggle_visibility_mode, LAYER_OT_bake_visibility

class LAYER_UL_list(UIList):
    """UIList for displaying custom layers (collection groups)."""
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        if self.layout_type in {'DEFAULT', 'COMPACT'}:
            scene = context.scene
            current_mode = get_layer_mode(item, context)

            row = layout.row(align=True)
            row.prop(item, "name", text="", emboss=False, icon_value=icon)
            row.prop(item, "color_tag", text="")

            op_row = row.row(align=True)
            op_row.alignment = 'RIGHT'

            # --- Holdout Button ---
            op_holdout = op_row.operator(
                LAYER_OT_set_view_layer_mode.bl_idname, 
                text="", 
                icon='HOLDOUT_ON',
                depress=(current_mode == 'HOLDOUT')
            )
            op_holdout.layer_index = index
            op_holdout.mode = 'HOLDOUT'

            # --- Indirect Only Button ---
            op_indirect = op_row.operator(
                LAYER_OT_set_view_layer_mode.bl_idname, 
                text="", 
                icon='INDIRECT_ONLY_ON',
                depress=(current_mode == 'INDIRECT')
            )
            op_indirect.layer_index = index
            op_indirect.mode = 'INDIRECT'

            # --- Reset Button ---
            op_reset = op_row.operator(
                LAYER_OT_set_view_layer_mode.bl_idname, 
                text="", 
                icon='RESTRICT_VIEW_OFF',
                depress=(current_mode == 'DEFAULT')
            )
            op_reset.layer_index = index
            op_reset.mode = 'DEFAULT'

            if scene.kt_layer_manager_handler_active:
                op_row.prop(item, "vis_viewport", text="", icon='RESTRICT_VIEW_OFF')
                op_row.prop(item, "vis_render", text="", icon='RESTRICT_RENDER_OFF')
                op_row.separator(factor=1.5)

            is_focused = scene.kt_groups_vis_control_layer_index == index and scene.kt_groups_vis_control_mode == 'FOCUS'
            op_focus = op_row.operator(LAYER_OT_toggle_visibility_mode.bl_idname, text="", icon='RESTRICT_SELECT_OFF', depress=is_focused)
            op_focus.layer_index = index
            op_focus.mode = 'FOCUS'

            is_soloed = scene.kt_groups_vis_control_layer_index == index and scene.kt_groups_vis_control_mode == 'SOLO'
            op_solo = op_row.operator(LAYER_OT_toggle_visibility_mode.bl_idname, text="", icon='HIDE_OFF', depress=is_soloed)
            op_solo.layer_index = index
            op_solo.mode = 'SOLO'


class COLLECTION_UL_list(UIList):
    """UIList for displaying collections within a layer."""
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        if self.layout_type in {'DEFAULT', 'COMPACT'}:
            if item.collection:
                layout.prop(item.collection, "name", text="", emboss=False, icon_value=icon)
            else:
                layout.label(text="Invalid Collection", icon='ERROR')


class LAYER_PT_panel(Panel):
    bl_label = "Groups"
    bl_idname = "LAYER_PT_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_parent_id = "VIEW3D_PT_k_tools_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        self.layout.label(text="", icon="OUTLINER_COLLECTION")
    
    def draw(self, context):
        layout = self.layout
        scene = context.scene

        # --- Layer List Section ---
        row = layout.row()
        row.prop(scene, "kt_layer_manager_handler_active", icon='PLAY' if scene.kt_layer_manager_handler_active else 'PAUSE')
        
        # Only show the bake button if the handler is active
        if scene.kt_layer_manager_handler_active:
            row = layout.row()
            row.operator(LAYER_OT_bake_visibility.bl_idname, icon='MOD_DATA_TRANSFER')
        
        row = layout.row()
        row.template_list("LAYER_UL_list", "", scene, "kt_layer_list", scene, "kt_layer_list_index")
        
        col = row.column(align=True)
        col.operator("layer_list.add", icon='ADD', text="")
        col.operator("layer_list.remove", icon='REMOVE', text="")
        
        col.separator()
        
        op_up = col.operator("layer_list.move", icon='TRIA_UP', text="")
        op_up.direction = 'UP'
        
        op_down = col.operator("layer_list.move", icon='TRIA_DOWN', text="")
        op_down.direction = 'DOWN'
        
        # --- Selected Layer Details Section ---
        if scene.kt_layer_list_index < 0 or not scene.kt_layer_list:
            return
            
        layer = scene.kt_layer_list[scene.kt_layer_list_index]
        
        box = layout.box()
        col = box.column()
        
        col.operator("layer_list.add_collection", text="Add Active Collection", icon='OUTLINER_COLLECTION')
        
        row = col.row()
        row.template_list("COLLECTION_UL_list", "", layer, "collections", scene, "kt_collection_list_index")
        
        op_col = row.column(align=True)
        op_col.operator("layer_list.remove_collection", icon='REMOVE', text="")
        
        col.separator()
        col.operator("layer_list.apply_color_tag", text="Apply Layer Color Tag", icon='BRUSH_DATA')
