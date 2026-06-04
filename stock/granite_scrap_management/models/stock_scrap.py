# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError

class StockScrap(models.Model):
    _inherit = 'stock.scrap'

    # Thêm 2 trường ẩn để định danh luồng dữ liệu của phân hệ Granite
    is_granite_order = fields.Boolean(string="Thuộc phiếu Granite", default=False)
    is_reusable_stone = fields.Boolean(string="Là đá tái chế (Kho Đá Thừa)", default=False)

    def action_validate(self):
        # 1. CHỐT CHẶN BẢO VỆ: Nếu thợ bấm nhầm Validate phiếu Tái chế bên giao diện 
        # mặc định của Odoo, hệ thống sẽ raise lỗi chặn lại ngay lập tức
        for scrap in self:
            if scrap.is_reusable_stone:
                raise ValidationError(
                    "Phiếu này đã được duyệt làm Đá Tái Chế thuộc quy trình riêng để chuyển về Kho Đá Thừa. "
                    "Bạn không được phép bấm xác nhận duyệt Hủy tại đây!"
                )
        
        # 2. Chạy hàm hạch toán trừ kho gốc của Odoo Core (Dành cho các phiếu Hủy thực sự)
        res = super(StockScrap, self).action_validate()
        
        # 3. Đồng bộ trạng thái về phiếu Granite Scrap Order gốc (Nhánh Hủy hoàn tất)
        for scrap in self:
            order = self.env['granite.scrap.order'].search([('scrap_id', '=', scrap.id)], limit=1)
            if order and order.state != 'done':
                order.write({
                    'state': 'done',
                    'scrap_date': fields.Datetime.now(),
                    # ĐÃ XÓA dòng 'warehouse_user_id': self.env.user.id theo yêu cầu tinh chỉnh của bạn
                })
                
                # Bắn thông báo cập nhật tiến độ về Chatter của Đơn bán hàng SO
                if order.sale_order_id:
                    order.sale_order_id.message_post(
                        body=f"Hệ thống hạch toán: Mảnh phế thải của phiếu sự cố {order.name} đã được xác nhận hủy và chuyển vào Kho Phế Phẩm Đá thành công."
                    )
        return res