# Demo Hadoop/Spark cluster trên 3 EC2

Một HDFS/YARN cluster trải trên ba EC2 Ubuntu 22.04; MapReduce và Spark là hai job riêng cùng đọc HDFS. Bộ này dành cho **demo trong mạng tin cậy**, chưa phải cấu hình production. Chưa tự tạo EC2 hoặc chạy lệnh trên AWS.

## Kiến trúc và giới hạn

| Thành phần | VM1 | VM2 | VM3 |
|---|---|---|---|
| NameNode / ZKFC | nn1 | nn2 | — |
| ResourceManager | rm1 | rm2 | — |
| DataNode / NodeManager | Có | Có | Có |
| JournalNode / ZooKeeper | Có | Có | Có |

HDFS replication 3; với 3 DataNode mỗi block có tối đa 3 bản, trên 3 VM. Khi một VM ngừng, còn hai bản và quorum 2/3; không thể khôi phục đủ 3 bản cho tới khi có DataNode thứ ba. Nếu ba EC2 cùng AZ thì mất AZ có thể mất cả cluster. Lưu backup bên ngoài cluster: replication không bảo vệ khỏi xóa nhầm hay lỗi cùng lúc. Không có bảo đảm RPO=0 cho dữ liệu đang ghi khi VM lỗi.

NameNode cấu hình `sshfence`: chỉ có thể cô lập tiến trình cũ khi SSH hoạt động và lệnh fencing thành công. **Mất mạng hoặc VM không thể SSH không chứng minh VM đã tắt**; không thay bằng `shell(true)`. Khi failover không hoàn tất, xác minh và cô lập/tắt EC2 cũ qua AWS trước khi can thiệp. Với production cần thiết kế và kiểm thử fencing cấp hạ tầng, bảo mật, backup và giám sát. RM HA không đảm bảo mọi job đang chạy tiếp tục; job có thể cần chạy lại. Ba VM là cấu hình tối thiểu, tài nguyên và khả năng chịu lỗi đồng thời hạn chế.

## 1. Chuẩn bị EC2

- Ba instance Ubuntu Server 22.04, mỗi instance khuyến nghị tối thiểu 2 vCPU, 8 GiB RAM; đĩa gp3 đủ chứa 3 bản dữ liệu, hệ điều hành, log và dữ liệu trung gian. Với replication 3, tổng dung lượng dữ liệu thực tế xấp xỉ ba lần dữ liệu gốc, chưa tính overhead.
- Cùng VPC, kết nối private IP hai chiều; ưu tiên các miền lỗi/AZ độc lập nếu môi trường cho phép và chấp nhận chi phí mạng liên AZ. Dùng địa chỉ private ổn định trong suốt demo.
- Security group: cho phép các node liên lạc nội bộ bằng một rule source là chính security group của cluster; chỉ mở SSH 22 từ IP quản trị. Không mở các cổng Hadoop/YARN/ZooKeeper ra Internet; truy cập UI qua SSH tunnel. Kiểm tra route và network ACL giữa các subnet/AZ.
- Các lệnh có nhãn **local** chạy trên máy của bạn; nhãn **VM** chạy qua SSH trên EC2. Dùng cùng user `ubuntu` và clone/copy repository tới `~/real-cluster-hadoop-spark` trên từng VM.
- Cần SSH không mật khẩu giữa hai NameNode bằng user cluster để `sshfence` hoạt động: tạo khóa riêng cho demo trên VM1 và VM2; thêm public key tương ứng vào `authorized_keys` của cả hai; kiểm tra host key và `ssh -o BatchMode=yes <private-ip> true` hai chiều. Không đưa private key vào Git. Không tái sử dụng EC2 key pair bằng cách sao chép private key lên VM.

Ví dụ tunnel UI từ local: `ssh -i /path/key.pem -L 9870:localhost:9870 ubuntu@PUBLIC_IP_VM1`. Truy cập `http://localhost:9870`; UI VM2 cần tunnel riêng. Nếu bind UI theo private IP, thay `localhost` trong phần đích tunnel bằng private IP tương ứng.

## 2. Cài và cấu hình

Trên **mỗi VM**, trong thư mục repository:

```bash
bash scripts/install-node.sh
```

Script cài các bản cố định Hadoop 3.5.0, Spark 4.0.0, ZooKeeper 3.9.3 và Java 17. Script tải archive Apache nhưng **chưa xác minh chữ ký/checksum**; hãy xác minh nguồn tải trước khi sử dụng trong môi trường quan trọng. Thư mục `/opt` và `/var/lib/hadoop-demo` thuộc user chạy script. Script không định dạng HDFS.

Trên **local**, chỉnh IP trong `config/cluster.env`:

```bash
cp config/cluster.env.example config/cluster.env
# Sửa NODE1, NODE2, NODE3 thành private IP thực tế.
python3 scripts/render.py config/cluster.env build
```

Copy thư mục `build/node1`, `build/node2`, `build/node3` đến đúng VM, ví dụ sử dụng `scp -r -i /path/key.pem build/node1 ubuntu@PUBLIC_IP_VM1:~/cluster-config` rồi lặp lại cho hai VM còn lại. Cấu hình mặc định dùng `/opt/hadoop`, `/opt/spark`, `/opt/zookeeper`, `/var/lib/hadoop-demo` và user `ubuntu`; nếu thay đổi phải sửa cả các đường dẫn trong phần cài đặt và lệnh bên dưới.

Trên **mỗi VM**, sau khi copy đúng thư mục cấu hình:

```bash
cp ~/cluster-config/{core-site.xml,hdfs-site.xml,yarn-site.xml,mapred-site.xml,hadoop-env.sh} /opt/hadoop/etc/hadoop/
cp ~/cluster-config/spark-env.sh /opt/spark/conf/
cp ~/cluster-config/zoo.cfg /opt/zookeeper/conf/zoo.cfg
cp ~/cluster-config/myid /var/lib/hadoop-demo/zookeeper/myid
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export HADOOP_HOME=/opt/hadoop
export HADOOP_CONF_DIR=/opt/hadoop/etc/hadoop
```

## 3. Khởi tạo cluster mới

**Chỉ thực hiện cho cluster hoàn toàn mới và thư mục dữ liệu rỗng.** `namenode -format` và `zkfc -formatZK` là thao tác khởi tạo; không chạy lại trên cluster đã có dữ liệu. Không tự xóa thư mục dữ liệu để thử lại. Trước khi chạy, kiểm tra `name`, `data`, `journal`, `zookeeper` trên từng VM và xác nhận không chứa dữ liệu cần giữ; `zookeeper/myid` vừa tạo là ngoại lệ.

Trên **cả 3 VM**:

```bash
/opt/zookeeper/bin/zkServer.sh start
/opt/hadoop/bin/hdfs --daemon start journalnode
```

Kiểm tra `zkServer.sh status` trên từng node: một leader, hai follower; `jps` có `JournalNode`. Sau đó trên **VM1**:

```bash
/opt/hadoop/bin/hdfs namenode -format
/opt/hadoop/bin/hdfs --daemon start namenode
```

Trên **VM2**, sau khi NameNode VM1 và cả ba JournalNode đã chạy:

```bash
/opt/hadoop/bin/hdfs namenode -bootstrapStandby
/opt/hadoop/bin/hdfs --daemon start namenode
```

Trên **VM1**, khởi tạo ZooKeeper cho HDFS một lần:

```bash
/opt/hadoop/bin/hdfs zkfc -formatZK
```

Trên **VM1 và VM2**:

```bash
/opt/hadoop/bin/hdfs --daemon start zkfc
/opt/hadoop/bin/yarn --daemon start resourcemanager
```

Trên **cả 3 VM**:

```bash
/opt/hadoop/bin/hdfs --daemon start datanode
/opt/hadoop/bin/yarn --daemon start nodemanager
```

Chờ bầu chọn hoàn tất rồi kiểm tra trên VM1 hoặc VM2:

```bash
/opt/hadoop/bin/hdfs haadmin -getServiceState nn1
/opt/hadoop/bin/hdfs haadmin -getServiceState nn2
/opt/hadoop/bin/yarn rmadmin -getServiceState rm1
/opt/hadoop/bin/yarn rmadmin -getServiceState rm2
/opt/hadoop/bin/hdfs dfsadmin -report
```

Kỳ vọng mỗi cặp có một `active`, một `standby`, và báo 3 DataNode live. Kiểm tra `jps` và log tại `/opt/hadoop/logs` nếu không đạt; không tiếp tục định dạng lại.

## 4. Chạy hai luồng

Trên **VM1** hoặc VM còn sống, trong repository:

```bash
/opt/hadoop/bin/hdfs dfs -mkdir -p /demo/input
/opt/hadoop/bin/hdfs dfs -put data/input.txt /demo/input/
bash scripts/run-jobs.sh demo01
/opt/hadoop/bin/hdfs dfs -cat '/demo/output/demo01/mapreduce/part-*' | sort
/opt/hadoop/bin/hdfs dfs -cat '/demo/output/demo01/spark/part-*' | sort
```

Kết quả kỳ vọng của mỗi luồng:

```text
cluster  2
data     2
hadoop   3
spark    2
```

Các cột cách nhau bằng tab. Script không xóa output; mỗi lần dùng run ID mới. File mẫu nhỏ nhằm kiểm tra chức năng, **không chứng minh xử lý nhiều block**. Để trình diễn nhiều block và nhiều task, tạo dataset lớn hơn kích thước block cấu hình, kiểm tra `hdfs fsck /demo/input -files -blocks -locations`, và xem task trên YARN UI. Hai job dùng cùng quy tắc tách từ ASCII chữ/số. Không thêm file mẫu trùng tên nếu đã tồn tại.

## 5. Demo lỗi và đối chiếu dữ liệu

1. Ghi nhận `hdfs dfsadmin -report`, `hdfs fsck /demo/input -files -blocks -locations`, trạng thái HA, checksum file đầu vào khi còn đủ 3 node; lưu kết quả WordCount.
2. Để thử worker trước, **stop EC2 VM3** từ AWS Console; chờ HDFS/YARN phát hiện node mất. Trên VM1 chạy lại với run ID khác. Kiểm tra input đọc được, đầu ra bằng kết quả trước đó và số DataNode live giảm còn 2. Trong thời gian này các block sẽ under-replicated; chờ có đủ node mới phục hồi replication 3.
3. Khởi động lại VM3, khởi động lại các daemon trên VM3 và đợi DataNode đăng ký. Quá trình này không tự chạy sau reboot vì repo chưa cấu hình systemd. Kiểm tra lại ba DataNode và replication.
4. Thử NameNode/RM: chỉ sau khi đã kiểm tra fencing, tắt tiến trình active hoặc stop VM active một cách có kiểm soát từ AWS Console. Xác nhận trạng thái failover thực tế, đọc dữ liệu và chạy lại cả hai job. Nếu failover không thành công do fencing, xác nhận EC2 cũ đã stop và cô lập trước khi xử lý thủ công theo tài liệu HA; không ép chuyển active khi còn khả năng hai NameNode hoạt động.
5. Kiểm tra job và checksum đầu vào trước/sau. Với file đang được ghi, driver chết hoặc output chưa hoàn thành, kết quả phụ thuộc tình trạng thực tế; dùng run ID mới để chạy lại.

Bộ này không cung cấp failover tự động cấp EC2 hay backup bên ngoài. RTO và khả năng tiếp tục job cần đo trên cluster thực tế.
