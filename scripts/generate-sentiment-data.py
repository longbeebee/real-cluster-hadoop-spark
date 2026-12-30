#!/usr/bin/env python3
"""Small reproducible synthetic dataset. Not a real-world benchmark."""
from pathlib import Path

out = Path(__file__).resolve().parents[1] / 'data' / 'sentiment'
out.mkdir(parents=True, exist_ok=True)
phrases = {
    'positive': ['rất hài lòng', 'chất lượng tuyệt vời', 'giao hàng nhanh', 'sản phẩm tốt', 'nhân viên thân thiện', 'đóng gói cẩn thận', 'trải nghiệm thú vị', 'giá cả hợp lý', 'dịch vụ chu đáo', 'sẽ ủng hộ tiếp'],
    'negative': ['rất thất vọng', 'chất lượng tệ', 'giao hàng chậm', 'sản phẩm hỏng', 'nhân viên thiếu lịch sự', 'đóng gói cẩu thả', 'trải nghiệm tồi', 'giá cả quá đắt', 'dịch vụ kém', 'không quay lại'],
    'neutral': ['đã nhận hàng', 'sản phẩm màu xanh', 'gói hàng có hai món', 'đơn hàng đến hôm nay', 'sản phẩm có kích thước vừa', 'đã xem thông tin', 'nhân viên gọi điện', 'đơn hàng đang vận chuyển', 'sản phẩm như mô tả', 'đã thanh toán đơn hàng'],
}
contexts = ['đơn hàng hôm nay', 'khi mua ở cửa hàng', 'sau khi dùng sản phẩm', 'lần mua đầu tiên', 'sau khi nhận hàng', 'theo thông tin trên ứng dụng']
rows = []
for label, examples in phrases.items():
    for i, phrase in enumerate(examples):
        for j, context in enumerate(contexts):
            rows.append(f'{label[:3]}-{i:02d}-{j:02d}\t{label}\t{phrase} {context}\n')
queries = [
 ('q01','giao hàng nhanh và đóng gói cẩn thận','positive'),
 ('q02','tôi rất hài lòng dịch vụ chu đáo','positive'),
 ('q03','chất lượng tuyệt vời sản phẩm tốt','positive'),
 ('q04','giao hàng chậm và sản phẩm hỏng','negative'),
 ('q05','rất thất vọng vì dịch vụ kém','negative'),
 ('q06','chất lượng tệ giá cả quá đắt','negative'),
 ('q07','đã nhận hàng và thanh toán đơn hàng','neutral'),
 ('q08','đơn hàng đang vận chuyển hôm nay','neutral'),
 ('q09','sản phẩm màu xanh như mô tả','neutral'),
]
(out / 'train.tsv').write_text(''.join(rows), encoding='utf-8')
(out / 'queries.tsv').write_text(''.join('\t'.join(q)+'\n' for q in queries), encoding='utf-8')
print('training rows:', len(rows), 'query rows:', len(queries))
