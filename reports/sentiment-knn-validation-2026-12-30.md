# KNN sentiment demo — kết quả kiểm thử 2026-12-30

Phạm vi: cluster EC2 demo 3 node, HDFS HA và YARN, Hadoop 3.5.0, Spark 4.0.0. Tập mẫu tổng hợp, k=3; đây không phải đánh giá chất lượng mô hình trên dữ liệu thực tế.

## Dữ liệu và thuật toán

- `train.tsv`: 180 dòng, 3 nhãn; SHA-256 `552c482a4dd169165514dc016ad570b2b48a3651999c8890e36fbf1da394be84`.
- `queries.tsv`: 9 dòng có expected label; SHA-256 `e96fee15569d6bf2773360814731b3e49ec31193a02ae2bc1374dd821a7f3062`.
- HDFS input `/demo/sentiment/v1/`; mỗi file 1 block, replication 3. Input split/partition chia nhỏ để xử lý song song, không phải nhiều block HDFS.
- Cosine trên tập từ Unicode, chọn 3 láng giềng, hòa điểm theo training ID; hòa phiếu theo nhãn. Điểm cao nhất 0 trả `unknown`.

## Bình thường

- MapReduce application `application_1798086259628_0017`: 6 input split, 6 map task, hoàn tất thành công.
- Spark application `application_1798086259628_0018`: log stage 0 ghi nhận task trên cả `172.31.26.186`, `172.31.24.252` và `172.31.18.84`.
- Hai output `/demo/sentiment/output/baseline-v3/{mapreduce,spark}` giống nhau sau sort; đúng 9/9 nhãn tổng hợp. 9/9 không phải ước lượng chất lượng thực tế.

## Mất node 3 trước khi submit

EC2 `i-095abd027b67326bc` đã stopped. YARN còn 2 worker; train/query đọc được với SHA-256 trùng bản local. Cả hai job `/demo/sentiment/output/fault-v1/{mapreduce,spark}` thành công, có `_SUCCESS`, output khớp baseline. `fsck` trên NameNode active ghi nhận 2 block input under-replicated, `Live_repl=2`, missing blocks 0. Node 3 sau đó được khởi động lại.

## Mất node 3 khi task KNN đang chạy

Đặt `KNN_DEMO_PAUSE_SECONDS=25` để tạo khoảng quan sát; mỗi task tạm dừng sau bản ghi đầu, không thay đổi kết quả tính toán. Đây là fault injection có chủ đích, không phải benchmark hiệu năng.

- **Spark:** application `application_1798086259628_0021`. Task partition 2 attempt 0 trên node 3 bị mất khi executor 3 chết; Spark chạy attempt 1 trên node 1 và hoàn thành. Ứng dụng `SUCCEEDED`, `_SUCCESS` tồn tại, `/demo/sentiment/output/during-v1/spark` khớp baseline.
- **MapReduce:** application `application_1798086259628_0022`. Hai attempt `m_000002_0`, `m_000005_0` trên node 3 bị `KILLED` với diagnostic lost node; các attempt `_1` tương ứng thành công trên node 1. Một speculative attempt khác bị hủy vì attempt `_1` hoàn thành trước. Job thành công, `_SUCCESS` tồn tại, `/demo/sentiment/output/during-v1/mapreduce` khớp baseline.
- SHA-256 của cả hai file input giữ nguyên khi node 3 tắt.

Sau khi khởi động lại node 3 và bốn daemon: 3 DataNode, 3 NodeManager; `fsck` input HEALTHY, mỗi file `Live_repl=3`, 0 missing/under-replicated block; checksum input không đổi. Public IP EC2 có thể thay đổi sau stop/start.

Đây là xác nhận trong một lần diễn tập đối với file đã đóng, job batch và mất một worker. Không chứng minh RPO=0 khi đang ghi, backup, mất NameNode active, mất Spark driver hay mất toàn cluster. HDFS replication không thay thế backup. Trong test MapReduce khác trước đây, client từng trả lỗi kết nối JobHistory Server sau khi YARN báo SUCCEEDED; luôn kiểm tra cả exit code, trạng thái YARN, log và `_SUCCESS`.

## Tập train lớn và tối ưu top-k

Tập `/demo/sentiment/v2-large/train.tsv` được sinh tái lập từ 180 câu train demo, có 4.231.924 dòng và 314.572.841 byte (~300 MiB). Các câu được lặp lại với ID duy nhất; không coi các dòng này là các ý kiến thực tế độc lập. SHA-256 bản local và HDFS là `10bea363640616bd7edad8586cbee602cdb4bbd8bed727294b719c49aaf058e4`. File train có 3 block HDFS, mỗi block có 3 replica; query có 1 block, 3 replica.

Tối ưu top-k theo mapper/partition vẫn cho cùng kết quả với baseline trên tập nhỏ. Với tập lớn, MapReduce `application_1798086259628_0025` xử lý 6 input split, 4.231.924 map input records, phát 162 map output records và 9 dòng kết quả; Spark `application_1798086259628_0026` có task stage 0 trên cả 3 node. Hai output `/demo/sentiment/output/large-v1/{mapreduce,spark}` khớp nhau và khớp 9/9 nhãn query tổng hợp. Con số này không phải benchmark chất lượng; câu train lặp lại có thể ảnh hưởng kết quả láng giềng và biểu quyết.

Diễn tập lỗi với tập lớn: `KNN_DEMO_PAUSE_SECONDS=25` được dùng để quan sát MapReduce `application_1798086259628_0027`; hai map attempt đang chạy trên node 3 khi EC2 bị stop. ApplicationMaster có hai attempt FAILED, trong đó attempt thứ hai báo lost node; attempt thứ ba chạy trên node còn lại và job hoàn tất thành công. Spark `application_1798086259628_0028` được submit khi node 3 đã stopped, cũng thành công. Output `/demo/sentiment/output/large-failure-v1/{mapreduce,spark}` đều có `_SUCCESS` và khớp output baseline tương ứng. Trong lúc node 3 tắt, `fsck` báo 4 block input còn 2 replica, 0 missing; SHA-256 train không đổi. Phép thử này không tắt node giữa lúc Spark trên tập lớn đang chạy; trường hợp Spark mất executor giữa task được kiểm chứng ở tập nhỏ trong mục trước.

Sau khi khôi phục node 3 và bốn daemon, HDFS báo 3 DataNode, YARN 3 NodeManager; `fsck` dataset lớn HEALTHY, 3 replica/block và không có block thiếu; checksum train không đổi.
