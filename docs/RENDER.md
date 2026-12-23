# Chạy Chấm công AI Eco trên Render

Dùng [quantrinhansu123/chamcongaieco](https://github.com/quantrinhansu123/chamcongaieco), nhánh `main`. Chọn **một** trong hai cách dưới đây. Cách A tạo cả hai dịch vụ từ [render.yaml](../render.yaml). Cách B dành cho người muốn nhập hai file môi trường riêng.

**Chỉ dùng dữ liệu thử khi còn `STORAGE_BACKEND=sqlite`.** Trên [Render Free](https://render.com/docs/free), hồ sơ, vector, lịch sử công, liên kết ảnh, camera và webhook có thể mất khi dịch vụ ngủ, khởi động lại hoặc triển khai lại. CloudFly giữ ảnh đã tải lên. Không thể khôi phục bảng công chỉ từ ảnh. Chuyển sang [Supabase](#khi-có-supabase) và kiểm tra lưu bền trước khi vận hành.

## Đổi sang đăng nhập bằng mật khẩu trên dịch vụ đã có

1. Kiểm tra dữ liệu trước khi triển khai. SQLite tạm trên Render Free sẽ mất khi API triển khai lại. Nếu đã có hồ sơ cần giữ, dừng tại đây để sao lưu và chuyển sang nơi lưu bền vững.
2. Mở **chamcongaieco-api → Environment → Edit → Add variable → Import from .env**. Dán hai dòng từ tệp riêng `Render-passwords.env` rồi chọn **Save only**. Nếu nhập từng ô, dùng tên biến ở bên trái dấu `=` và toàn bộ giá trị `scrypt-v1:…` ở bên phải. Giữ nguyên hai khóa API và các biến CloudFly. Không nhập mật khẩu gốc, không thêm biến này vào Static Site và không commit tệp trên GitHub.

   | Tên biến | Quyền sau khi đăng nhập |
   | --- | --- |
   | `FACE_ADMIN_PASSWORD_HASH` | Quản trị, đăng ký nhân viên, cấu hình cổng và ERP |
   | `FACE_KIOSK_PASSWORD_HASH` | Trạm chấm công cá nhân và tập thể |

3. Trong **chamcongaieco-api** chọn **Manual Deploy → Deploy latest commit** trên nhánh `main`. Đợi `/readyz` trả `ready`. Làm tương tự với Static Site **chamcongaieco**. Tải lại trang để dùng giao diện mới. Nếu chỉ đổi mật khẩu sau khi cả hai dịch vụ đã chạy phiên bản mới, chỉ cần lưu và triển khai lại API.
4. Nhập mật khẩu quản trị ở ô **Mã truy cập** để kiểm tra quyền đăng ký. Chọn **Khóa phiên truy cập** rồi thử mật khẩu trạm. Trạm không có quyền đăng ký hoặc sửa cấu hình. Đây là mật khẩu dùng chung cho trạm, không phải tài khoản riêng từng nhân viên. Không lưu mật khẩu quản trị trong trình duyệt của máy chấm công.

Muốn tự đặt lại, trong thư mục gốc repo chạy `uv run --project backend python backend/scripts/password_hashes.py` ở terminal riêng. Nhập hai mật khẩu khác nhau, dài 15–128 ký tự, rồi xác nhận. Thao tác này chỉ in hai giá trị băm để cập nhật qua Environment. Không gửi mật khẩu qua chat.

Nếu chưa đặt cả hai biến băm, màn hình đăng nhập vẫn chấp nhận mã truy cập dài như phiên bản cũ. Khi bật mật khẩu, khóa API dài vẫn dành cho tích hợp máy chủ. Trình duyệt chỉ giữ mã phiên trong bộ nhớ. Tải lại trang, đóng tab hoặc khởi động lại API sẽ yêu cầu đăng nhập lại. Bấm **Khóa phiên truy cập** để thu hồi mã phiên ngay khi máy chủ nhận yêu cầu. Phiên quản trị tối đa 12 giờ, phiên trạm tối đa 24 giờ.

Trong 5 phút, sau 5 lần nhập sai từ cùng địa chỉ mà API nhận diện hoặc 30 lần sai trên toàn dịch vụ, API tạm giới hạn đăng nhập. Các trạm qua cùng proxy có thể cùng chịu giới hạn. Phiên đang hoạt động vẫn dùng được. Bộ đếm và phiên lưu trong bộ nhớ của một tiến trình, phù hợp cấu hình hiện tại với một instance và một worker.

## A. Tạo cả hai dịch vụ bằng Blueprint

1. Mở [Render Dashboard](https://dashboard.render.com/) và chọn đúng workspace. Bấm **New → Blueprint**. Kết nối GitHub nếu Render yêu cầu, cấp quyền cho repo `quantrinhansu123/chamcongaieco` và bấm **Connect**. Nếu repo chưa hiện, kiểm tra quyền của GitHub App với chủ repo hoặc dùng cách B.
2. Chọn nhánh `main`, đường dẫn `render.yaml` ở thư mục gốc. Đặt tên Blueprint, ví dụ `chamcongaieco`. Chọn đúng project và môi trường nếu có trường này. Khi cần, có thể [chuyển hai dịch vụ vào project](https://render.com/docs/projects) sau khi tạo.
3. Điền bốn ô dưới đây. Khi điền từng ô, chỉ dán giá trị sau dấu `=` đầu tiên. Giữ mọi dấu `=` ở cuối khóa. Không tải cả file `backend.env` lên giao diện.

| Biến do Render hỏi | Cách điền |
| --- | --- |
| `CLOUDFLY_BUCKET` | Tên bucket riêng tư được cấp cho ứng dụng, lấy từ `backend.env`. Không thêm `s3://` hoặc tên miền. |
| `CLOUDFLY_ACCESS_KEY_ID` | Access Key của tài khoản có quyền trên bucket. |
| `CLOUDFLY_SECRET_ACCESS_KEY` | Secret Key đi kèm Access Key. Dùng khóa mới nếu khóa cũ đã được chia sẻ qua chat. |
| `FACE_CORS_ORIGINS` | Nếu chưa biết URL giao diện, nhập tạm `https://pending.invalid` và thực hiện bước 5. Nếu đã có URL chính xác, nhập URL HTTPS của giao diện, bỏ dấu `/` cuối. |

4. Kiểm tra danh sách thay đổi chỉ tạo hai dịch vụ mới. Web Service `chamcongaieco-api` dùng Docker, Singapore, **Free**. Static Site `chamcongaieco` dùng thư mục `frontend`. Nếu có đề xuất thay đổi dịch vụ khác hoặc tính phí, kiểm tra lại trước khi bấm **Deploy Blueprint**. Không cần tạo Postgres. Xem [hướng dẫn Blueprint của Render](https://render.com/docs/infrastructure-as-code).
5. **Bắt buộc kiểm tra URL trước khi đăng ký nhân viên.** Mở Static Site và sao chép URL HTTPS thực tế trên đầu trang. Render có thể thêm hậu tố vào tên miền. Mở Web Service → **Environment → Edit**, thay `FACE_CORS_ORIGINS` bằng URL vừa sao chép, bỏ dấu `/` cuối. Chọn **Save and deploy**. Không giữ `pending.invalid` và không dùng `*`.
6. Trong Static Site → **Environment**, kiểm tra `VITE_API_URL` trùng URL HTTPS của Web Service. Blueprint lấy giá trị từ `RENDER_EXTERNAL_URL` của API. Nếu cần sửa thủ công, chọn **Save, rebuild, and deploy** để Vite đóng gói lại địa chỉ.
7. Mở **Environment** của API để lấy hai mã mới do Render tự tạo. `FACE_ADMIN_API_KEY` dành cho quản trị. `FACE_KIOSK_API_KEY` dành cho trạm. Mã của bản cũ không áp dụng cho bản tạo bằng Blueprint. Không nhập hai mã này vào Static Site.

Bốn biến nhập tay dùng `sync: false`. Sau lần tạo đầu, chỉnh chúng trong **Environment** của API. Các biến cố định như `STORAGE_BACKEND` được quản lý trong YAML. Khi đổi sang Supabase, cập nhật cả cấu hình Blueprint để lần đồng bộ tiếp theo không đặt lại SQLite. [Tài liệu biến môi trường của Blueprint](https://render.com/docs/blueprint-spec#environment-variables).

## B. Tạo thủ công và nhập hai file môi trường

Nếu đã dùng cách A, chuyển thẳng đến phần kiểm tra. Khi tạo thủ công, chọn đúng project và môi trường, bấm **New → Web Service** rồi **New → Static Site**. Cùng dùng repo `https://github.com/quantrinhansu123/chamcongaieco` và nhánh `main`. Chọn **Public Git Repository** nếu chưa liên kết GitHub và Render có tùy chọn này.

| Trường | Web Service | Static Site |
| --- | --- | --- |
| Name | `chamcongaieco-api` | `chamcongaieco` |
| Runtime | Docker | Static Site |
| Region và Instance Type | Singapore, Free | Giữ mặc định |
| Root Directory | **Để trống** | `frontend` |
| Dockerfile Path | `./backend/Dockerfile` | — |
| Docker Build Context Directory | `.` | — |
| Build Command | Dockerfile tự xử lý | `bun install --frozen-lockfile && bun run build` |
| Publish Directory | — | `dist` |
| Health Check Path | `/readyz` | — |
| Auto-Deploy | Off | Off |

1. Tạo Web Service trước. Trong **Environment Variables**, dùng **Add variable → Import from .env** hoặc nút nhập `.env` trên màn hình tạo mới. Dán nội dung của `backend.env` gồm 19 biến. Nếu đã có biến trùng, sửa giá trị hiện có. Giữ `APP_ENV=production`, `FACE_DOWNLOAD_MODELS=1`, `FACE_PHOTO_BACKEND=cloudfly` và ba biến CloudFly. Đặt tạm `FACE_CORS_ORIGINS=https://pending.invalid` thay cho địa chỉ cũ. Tạo hai mã Admin và Kiosk riêng, ngẫu nhiên, khác nhau, mỗi mã ít nhất 32 ký tự ASCII không chứa khoảng trắng. Có thể dùng nút **Generate** của Render nếu có. Nếu thay khóa CloudFly, cập nhật đồng thời Access Key và Secret Key. Bấm **Create Web Service** và chờ `/readyz` trả HTTP 200.
2. Tạo Static Site. Nhập `frontend.env` gồm đúng ba biến. Giữ `BUN_VERSION=1.4.0` và `NODE_VERSION=24.14.0`. Thay `VITE_API_URL` bằng URL HTTPS thực tế của Web Service vừa tạo, không thêm `/api`, `/readyz` hoặc dấu `/` cuối. Bấm **Create Static Site**. Mọi biến `VITE_*` có thể xuất hiện trong mã trình duyệt.
3. Trở lại Web Service → **Environment**. Đổi `FACE_CORS_ORIGINS` thành URL HTTPS thực tế của Static Site. Bấm **Save and deploy**. Khi đổi `VITE_API_URL` ở Static Site, chọn **Save, rebuild, and deploy**. Chỉ bắt đầu nhập dữ liệu sau lần deploy này.
4. Trên Static Site, thêm quy tắc **Redirects/Rewrites** từ `/*` đến `/index.html` với hành động **Rewrite**. Dùng các **Headers** trong [render.yaml](../render.yaml) để cấu hình quyền camera, chính sách bảo mật và cache. Nếu dùng tên miền API riêng, thêm đúng nguồn HTTPS và WSS của API vào `connect-src`.

Hai file xuất từ dịch vụ cũ chứa URL cũ. Không dùng nguyên hai URL này hoặc dùng file `.env.example` dành cho chạy local. Không đưa file chứa khóa lên GitHub. Xem [Import from .env](https://render.com/docs/configure-environment-variables#adding-in-bulk-from-a-env-file) và [cách Docker nhận biến lúc build](https://render.com/docs/docker).

## Kiểm tra sau khi tạo

1. Mở URL API kèm `/readyz`, kiểm tra HTTP 200 và `{"status":"ready"}`. Nếu build thiếu model, kiểm tra `FACE_DOWNLOAD_MODELS=1` và **Save, rebuild, and deploy**. Nếu thiếu `backend/pyproject.toml`, kiểm tra Root Directory trống và Docker Build Context là `.`.
2. Mở URL Static Site bằng HTTPS. Đăng nhập bằng mã quản trị, đăng ký hồ sơ thử sau khi có sự đồng ý, rồi **Khóa phiên truy cập**. Dùng mã kiosk để thử chấm cá nhân và nhóm. Kiểm tra biên nhận, thời gian và ảnh minh chứng. Không công khai camera RTSP trong LAN.
3. Nếu không đăng nhập được, so sánh hai URL theo bảng dưới. Nếu bị từ chối mã, kiểm tra mã thuộc đúng API vừa tạo. Nếu đã tạo đủ hai dịch vụ, dùng **Manual Deploy** khi cần cập nhật mã nguồn. Không tạo Blueprint thứ hai.

| Đặt biến ở đâu | Giá trị phải lấy từ đâu |
| --- | --- |
| API → `FACE_CORS_ORIGINS` | Địa chỉ Static Site nơi nhân viên mở trình duyệt |
| Static Site → `VITE_API_URL` | Địa chỉ Web Service chạy API |

## Giảm lưu lượng camera

- Với webcam của trình duyệt, chọn **Chấm công tập thể** và để tab hiển thị. Khi khung hình yên và bộ dò cục bộ đã sẵn sàng, trạm gửi một ảnh kiểm tra sau mỗi 15 giây. Khuôn mặt hoặc chuyển động sẽ kích hoạt gửi ảnh nhanh hơn, tối đa khoảng 6 ảnh/giây. Nếu bộ dò chưa tải được, trạm vẫn gửi ảnh kiểm tra mỗi giây. Ẩn tab sẽ dừng camera.
- Với **Chấm công**, lần bấm đầu và việc lấy lại biên nhận được xử lý ngay. Nếu máy chủ chưa thấy khuôn mặt, trình duyệt kiểm tra lại sau tối đa khoảng 3 giây khi cảnh đứng yên. Máy chủ vẫn kiểm tra danh tính và chống giả mạo trước khi ghi công.
- Trạm mới dùng WebSocket `changes-v1`. Máy chủ gửi đủ kết quả khi đổi trạng thái hoặc có lượt chấm công, chỉ gửi tọa độ và độ tin cậy khi hai trường này thay đổi. Trạm cũ vẫn nhận đủ kết quả. Ảnh minh chứng cá nhân và nhóm được nén sau nhận diện, tối đa 100.000 byte/ảnh.
- Theo dõi **Usage** trong Render. Tải giao diện, mô hình lần đầu, phản hồi API, ảnh gửi đi CloudFly và luồng xem trước RTSP đều dùng [băng thông đi ra](https://render.com/docs/outbound-bandwidth). Nếu cần xem RTSP cả ngày, dùng máy ở mạng nội bộ. Mở khung xem trước từ Render vẫn tải ảnh liên tục, kể cả khi không có người.

## Chấm công khi đeo khẩu trang

1. Mở **Đăng ký nhân viên** hoặc **Cập nhật ảnh** của đúng nhân viên. Sau khi có sự đồng ý, thu 5 góc hoặc tải ảnh rõ mặt lên. Với hồ sơ cũ, bộ ảnh mới sẽ thay bộ ảnh cùng mô hình.
2. Ở bước 3, chọn **Mở camera chụp khẩu trang** hoặc **Chọn ảnh khẩu trang**. Dùng khẩu trang thường đeo, nhìn thẳng, vùng mắt không bị che. Lưu bộ ảnh và kiểm tra số mẫu. Nếu ảnh không khớp, thử lại ở nơi đủ sáng.
3. Khi chấm, giữ yên đến khi có biên nhận. Nhãn khẩu trang chỉ mô tả trang phục. Cần vượt qua kiểm tra người thật, khớp danh tính, đủ số khung hình và qua thời gian chờ mới ghi công. Chế độ tự động có thể ghi ra khi một người trở lại sau thời gian chờ. Nên kiểm thử riêng trên camera thật khi có và không có khẩu trang, cả với người lạ.
4. Xem [hướng dẫn trạm Windows](../office/README.md) nếu cần nhận diện tại công ty. Không dùng cơ sở dữ liệu tạm trên Render để lưu công chính thức.

## Ảnh minh chứng trên CloudFly

- Cấu hình ở **Web Service → Environment** gồm `FACE_PHOTO_BACKEND=cloudfly`, `CLOUDFLY_BUCKET` và hai biến bí mật `CLOUDFLY_ACCESS_KEY_ID`, `CLOUDFLY_SECRET_ACCESS_KEY`. Ưu tiên khóa riêng cho ứng dụng. Endpoint HTTPS là `s3.cloudfly.vn`. Blueprint đã chọn CloudFly. Dùng lại bucket cũ sẽ lưu ảnh của cả hai bản trong cùng một nơi.
- Giữ bucket riêng tư, ACL chỉ có chủ sở hữu và không gắn bucket policy. API kiểm tra quyền khi khởi động và trước mỗi lần ghi. Nếu API không khởi động, kiểm tra khóa, quyền đọc ACL, quyền đọc chính sách và kết nối CloudFly. Không mở quyền công khai để xử lý lỗi.
- Mở `/api/system/capabilities` bằng phiên đã xác thực để xem `photo_backend`. Giá trị mong đợi là `cloudfly`. Tệp JPEG nằm ở `YYYY-MM-DD/single|group/in|out|punch/UUID.jpg`. Địa chỉ `s3://` trong cơ sở dữ liệu chỉ là tham chiếu nội bộ. Xem ảnh bằng tài khoản CloudFly được phân quyền.
- Khi lỗi lưu ảnh cá nhân, API trả 503 và giữ lượt chờ. Gửi lại cùng UUID trước khi hết hạn để giữ ảnh đầu tiên. Luồng nhóm ghi công trước, tải ảnh qua hàng đợi. Kiểm tra `evidence_queue.failed` và `dropped` để phát hiện thiếu ảnh. Lượt nhóm đã ghi vẫn có thể thiếu ảnh nếu mạng lỗi hoặc dịch vụ dừng. Lập lịch sao lưu và xóa ảnh theo quy định của đơn vị.

## Theo dõi API

Trong UptimeRobot, chọn **HTTP / website monitoring**, dùng URL thực tế của Web Service mới kèm `/healthz`, đặt 5 phút, giữ vị trí mặc định và chọn người nhận cảnh báo. Không nhập khóa. Endpoint hỗ trợ HEAD và GET, chỉ kiểm tra tiến trình HTTP. Dùng `/readyz` để kiểm tra thêm mô hình và cơ sở dữ liệu. Giám sát không bảo đảm máy chủ luôn chạy hoặc giữ được SQLite.

## Khi có Supabase

1. Người phụ trách Supabase kiểm tra schema, quyền và backup. Nếu dùng chung với ứng dụng khác, đặc biệt kiểm tra `public.employees`, `public.attendance`, trigger, RPC và các lệnh thu hồi quyền. Dừng nếu xung đột. Không chạy script khởi tạo vào bảng nhân sự hiện hữu.
2. Trong schema dành cho ứng dụng này, theo [hướng dẫn chuyển đổi](MIGRATION.md). Dự án trống chạy các tệp trong `backend/supabase/` theo thứ tự `schema.sql` → `003_runtime.sql` → `004_multiface_erp.sql` → `005_gallery_sync.sql` → `006_cloudfly_evidence.sql`. Kiểm tra RPC phiên bản trả về đúng một trường `revision` khi không có thay đổi.
3. Trong **Environment** của API, thêm `SUPABASE_URL`, `SUPABASE_SECRET_KEY` phía máy chủ và chuyển `STORAGE_BACKEND` thành `supabase` trong cùng một lần lưu. Deploy lại API. Chuyển cấu hình không sao chép dữ liệu SQLite tạm.
4. Giữ `FACE_PHOTO_BACKEND=cloudfly` cùng các biến CloudFly khi chuyển database. Backend ghi biên nhận sau khi kiểm tra ảnh trên S3. RPC kiểm tra biên nhận trước khi xác nhận công cá nhân. Nếu chọn `auto` với Supabase, backend dùng bucket riêng tư `attendance-photos` trong Supabase Storage và RPC kiểm tra `storage.objects`.
5. Thử đăng ký hồ sơ có đồng ý, vào/ra, gửi lại cùng UUID và kiểm tra kết quả sau khi restart. Kiểm tra ảnh riêng tư, thu hồi quyền nhân viên và phân quyền trạm. Sao lưu cả DB lẫn ảnh.

## Giới hạn nghiệm thu

Render Free có thể ngủ và có tài nguyên giới hạn. Nghiệm thu lại độ trễ, tỷ lệ nhận nhầm, chống giả mạo, tải nhiều camera và quyền sử dụng trọng số mô hình trước khi chấm công chính thức. Xem [vận hành](OPERATIONS.md), [nhận diện nhóm và ERP](MULTI_FACE_AND_ERP.md) và [nguồn mô hình](../THIRD_PARTY_NOTICES.md).
