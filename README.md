# WriteLab · IELTS Academic Writing trên macOS

Ứng dụng Python cho Mac. Giao diện dùng AppKit và WebKit trên máy, dữ liệu lưu trong SQLite. Phiên bản này được xây dựng và thử trên Mac Apple Silicon với Python 3.12.

## 1. Mở ứng dụng

Mở **WriteLab** bằng Spotlight hoặc vào thư mục `~/Applications/WriteLab.app` trong Finder. Bản đóng gói có sẵn Python và các thư viện. Bạn cũng có thể mở từ Terminal.

```zsh
open "$HOME/Applications/WriteLab.app"
```

Lần đầu mở, bạn có sẵn một cặp đề mẫu để viết và lưu ngoại tuyến. Chọn **Lịch sử → Xem bài chấm mẫu** để thử bảng **Ghi chú**, bộ lọc lỗi, nhận xét và bản viết lại. Dấu đã ôn trong ví dụ chỉ dùng để thử, tách riêng khỏi bài của bạn.

## 2. Kết nối GPT

### Dùng gói ChatGPT Plus trên Mac

WriteLab ưu tiên **Gói ChatGPT** khi chưa chọn nguồn GPT. Ba mục **Gói ChatGPT**, **9Router** và **API Key** dùng thông tin kết nối riêng. Khi đăng nhập thành công, WriteLab chuyển sang gói ChatGPT và không tự chuyển sang API Key khi hết hạn mức, mất kết nối hoặc đăng xuất.

1. Mở **Cài đặt → Gói ChatGPT → Continue with ChatGPT**. Có thể dùng **⌘,** hoặc nút kết nối trên thanh đầu cửa sổ.
2. Trong trình duyệt mặc định, đăng nhập trên trang của OpenAI. Chọn đúng tài khoản và không gian làm việc. Xem quyền được yêu cầu, bật **Use your ChatGPT plan** nếu muốn dùng hạn mức gói, rồi xác nhận. Không dán mật khẩu, mã đăng nhập hoặc đường dẫn trả về vào WriteLab.
3. Trình duyệt sẽ quay lại địa chỉ nội bộ `127.0.0.1` trên máy. Giữ WriteLab mở đến khi nhận phản hồi. Nếu đã quá 5 phút, hủy hoặc đóng trang cũ rồi bắt đầu lại từ ứng dụng.
4. Quay lại WriteLab, bấm **Chọn model**. Chọn **Model GPT** và **Band mục tiêu** rồi **Lưu cài đặt**. Model đã chọn dùng cho cả tạo đề, hỏi thêm và chấm bài. Nếu chưa chọn, ứng dụng dùng model GPT đầu tiên mà OpenAI liệt kê cho tài khoản.
5. **Làm mới model** cập nhật danh sách từ OpenAI. Nếu model đã chọn không còn trong danh sách, ứng dụng sẽ hiển thị lựa chọn đầu tiên khả dụng. **Thêm tài khoản** cho phép liên kết thêm tài khoản hoặc không gian làm việc. Khi đổi giữa các tài khoản đã lưu, hãy chọn model và bấm **Lưu cài đặt**.

Dùng gói ChatGPT phụ thuộc vào quyền của tài khoản và tình trạng triển khai của OpenAI. Danh sách model trong WriteLab có thể khác danh sách trong giao diện ChatGPT. Yêu cầu hợp lệ dùng hạn mức hoặc tín dụng của gói. Mở **Quản lý hạn mức** để kiểm tra [mức dùng và quyền của ứng dụng](https://chatgpt.com/settings/usage). Không tự động gửi lại yêu cầu chấm khi kết nối bị ngắt. Xem thêm [hướng dẫn OpenAI về kết nối ứng dụng](https://learn.chatgpt.com/docs/sign-in-with-chatgpt) và [giới hạn hiện tại của tích hợp](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations).

WriteLab dùng OAuth với PKCE, kiểm tra ID token và giữ phiên trong các tệp riêng tư trên máy. Ứng dụng tự gia hạn phiên khi cần. **Đăng xuất** xóa token trên máy và yêu cầu OpenAI thu hồi phiên. Địa chỉ email, mã đăng ký và mã cài đặt được giữ lại để đăng nhập lại. Nếu máy đang ngoại tuyến, kiểm tra quyền truy cập trong cài đặt ChatGPT. Các bài viết được lưu chung trong hồ sơ macOS này, kể cả khi đổi tài khoản ChatGPT.

### Dùng 9Router

Bản cài trên Mac này có 9Router riêng. Bạn có thể dùng cách này khi tài khoản không có quyền chia sẻ gói ChatGPT với WriteLab. 9Router cần một nguồn GPT bạn được phép dùng. Việc cài router không mở thêm quyền cho tài khoản Plus. Hạn mức và chi phí phụ thuộc vào nguồn bạn cấu hình.

1. Chọn **Cài đặt → 9Router → Trên Mac · WriteLab**. Bấm **Mở Dashboard ↗** để bật 9Router tại [trang quản trị nội bộ](http://127.0.0.1:20128/dashboard).
2. Làm theo màn hình thiết lập và đăng nhập Dashboard. Hãy đặt mật khẩu riêng. Trong **Providers**, kết nối một nhà cung cấp GPT bạn có quyền sử dụng. Ghi nhớ tiền tố của nguồn đã kết nối.
3. Nếu bật yêu cầu key trong 9Router, tạo key riêng cho WriteLab trong Dashboard và nhập vào **API key của 9Router**. Đây là key do router cấp cho ứng dụng. Bạn có thể lưu trong macOS Keychain hoặc bỏ chọn để chỉ dùng cho phiên hiện tại.
4. Bấm **Tải model**. Nhập một phần tên để tìm và chọn đúng mã có tiền tố nhà cung cấp, hoặc nhập mã đầy đủ bằng tay. Danh sách có thể chứa model chưa được cấp quyền. WriteLab chỉ liệt kê các mã GPT dùng cho văn bản.
5. **Thử model** gửi một câu kiểm tra JSON rất ngắn qua router, có thể tính vào hạn mức của nguồn. Bài viết và lịch sử không đi kèm phép thử này. Sau khi kiểm tra, chọn band và **Lưu cài đặt**. Nút kết nối trên thanh đầu sẽ hiện **9Router**.
6. Dùng **Tạo đề mới**, **Gửi** trong bảng gợi ý hoặc **Chấm bài** như bình thường. Dữ liệu được gửi đến router và nhà cung cấp theo cấu hình của bạn. Kiểm tra tính năng lưu yêu cầu và chuyển nguồn trong Dashboard nếu bài chứa thông tin riêng tư.

Nếu đã có máy chủ riêng, chọn **9Router có sẵn**, nhập địa chỉ API, ví dụ `https://router.example.com/v1`. WriteLab chỉ cho phép HTTP với địa chỉ loopback trên máy Mac. Bạn phải tự quản lý máy chủ này. Đổi địa chỉ sẽ không tự chuyển key từ địa chỉ cũ sang địa chỉ mới. Để gỡ key từng lưu, chọn đúng kết nối và bấm **Gỡ key đã lưu**.

Bản riêng chỉ chạy khi bạn yêu cầu qua WriteLab. **Dừng** tắt tiến trình do WriteLab mở. Tiến trình này cũng dừng khi thoát WriteLab bình thường. Khi bấm tải, thử hoặc gửi yêu cầu bằng kết nối này, WriteLab sẽ khởi động lại 9Router nếu cần. Nếu cổng 20128 đã được sử dụng bởi một 9Router khác, hãy chọn **9Router có sẵn**.

Tài liệu của dự án gồm [thiết lập nguồn trong 9Router](https://github.com/decolua/9router/blob/master/gitbook/content/en/getting-started/quick-start.md) và [tích hợp ứng dụng qua Chat Completions](https://github.com/decolua/9router/blob/master/gitbook/content/en/integration/other-tools.md).

### Dùng API Key tính phí riêng

1. Mở **Cài đặt → API Key**. Chọn **Lấy API key** để đến [trang API key của OpenAI](https://platform.openai.com/api-keys).
2. Dán key vào ô **OpenAI API key**. Giữ tùy chọn **Lưu key trong macOS Keychain** nếu muốn dùng lại. Bỏ chọn để chỉ giữ trong bộ nhớ tới khi thoát.
3. Chọn model GPT mà tài khoản API của bạn có quyền sử dụng. Mặc định là `gpt-5.4-mini`. Danh sách chỉ cho phép GPT. Lựa chọn hiện tại áp dụng cho tạo đề, gợi ý và chấm bài. Bạn có thể đổi giữa các lần gọi.
4. Chọn **Band mục tiêu**, mặc định **7.0**, rồi bấm **Lưu cài đặt**. Lưu cấu hình không gọi API. Key được xác thực khi bạn gửi yêu cầu đầu tiên.

### Dữ liệu gửi khi học

Khi tạo đề, GPT soạn cả hai Task cùng gợi ý tương ứng trong **một yêu cầu API**. Yêu cầu bao gồm hướng dẫn Markdown, hồ sơ giáo viên, chủ đề, dạng biểu đồ, band mục tiêu và tối đa tám tên đề gần nhất để giảm trùng lặp. Vì gợi ý được chuẩn bị sẵn, lần tạo đề có thể lâu hơn và dùng nhiều token hơn. Mở hoặc ẩn gợi ý không gọi API.

Gửi câu hỏi riêng và chấm một Task là những yêu cầu độc lập. Mỗi yêu cầu dùng nguồn GPT đang chọn. Khi hỏi thêm, ứng dụng gửi đề của Task đang mở, số liệu nếu là Task 1, hồ sơ giáo viên, band mục tiêu và câu hỏi. Khi chấm, ứng dụng gửi thêm bài viết cần chấm. Kết nối trực tiếp với OpenAI dùng Responses API với `store=False`. 9Router dùng `/v1/models` và `/v1/chat/completions`, theo chính sách lưu dữ liệu của router và nhà cung cấp. Không đưa thông tin riêng tư vào bài hoặc prompt nếu bạn không muốn gửi thông tin đó đến dịch vụ đã chọn.

Nếu chạy từ Terminal, bạn có thể đặt biến `OPENAI_API_KEY`. Thứ tự sử dụng là key tạm trong phiên, biến môi trường, rồi Keychain. Ứng dụng mở bằng Finder có thể không nhận biến của Terminal. Không ghi key vào mã nguồn, tệp Markdown hay SQLite.

## 3. Tạo đề và viết bài

- Chọn **Tạo đề mới** hoặc **⌘N**. Để trống chủ đề để GPT tự chọn, hoặc nhập yêu cầu như *Social – ảnh hưởng của mạng xã hội đến tình bạn. Task 2 dạng Discuss both views. Task 1 so sánh các nhóm tuổi.*
- Task 1 hỗ trợ biểu đồ đường, cột nhóm và bảng số liệu. GPT tạo dữ liệu giả định. Ứng dụng kiểm tra số cột, số chuỗi, nhãn và giá trị trước khi vẽ hình vector. Đưa con trỏ lên hình để đọc số, chuyển sang **Xem bảng số liệu** hoặc bấm biểu tượng phóng to. Khi chấm, GPT nhận đúng bộ dữ liệu dùng để vẽ.
- Nhấn **Bắt đầu** khi bạn sẵn sàng đọc đề. Nếu chưa bấm, đồng hồ tự chạy khi gõ hoặc nhập bài lần đầu. Bạn có **60 phút liên tục cho cả hai Task**, có thể phân bổ theo ý mình. Đồng hồ vẫn chạy khi chuyển Task, mở gợi ý, xem lịch sử, cho máy ngủ hoặc thoát ứng dụng.
- Nút hình tờ giấy cạnh số từ cho phép nhập cả bài có bốn đoạn. Nút phóng to bên cạnh mở chế độ tập trung. Nội dung tự lưu sau khi gõ, hoặc nhấn **⌘S**.
- Số từ là ước tính. Tiêu đề các ô không tính vào bài. Có thể chấm bản chưa hoàn chỉnh, ứng dụng sẽ nhắc nếu thiếu từ.

| Bài | Các ô theo thứ tự | Thời gian gợi ý | Tối thiểu |
| --- | --- | --- | --- |
| Task 1 | Introduction, Overview, Body 1, Body 2 | 20 phút | 150 từ |
| Task 2 | Introduction, Body 1, Body 2, Conclusion | 40 phút | 250 từ |

### Nộp bài và luyện lại

Đồng hồ chuyển màu khi chỉ còn 5 phút. Khi hết giờ hoặc bạn xác nhận **Nộp bài** sớm, ứng dụng lưu riêng nội dung cả hai Task. Nộp bài không tự động gửi bài tới GPT. Nếu đang đóng ứng dụng khi hết giờ, WriteLab giữ bản nháp cuối đã lưu làm bài thi khi bạn mở lại.

- Bấm **Xem bài** bên cạnh đồng hồ để xem bản đã nộp. Chọn Task rồi bấm **Chấm Task 1** hoặc **Chấm Task 2** để chấm đúng nội dung lúc nộp.
- Chọn **Luyện tiếp** để chỉnh sửa nháp. Nút **Chấm bài** ở dưới khung viết chấm bản hiện tại. Các chỉnh sửa sau khi nộp không thay đổi bản đã nộp.
- Bấm **Làm lại đề** trong cửa sổ bài đã lưu để mở một lượt 60 phút mới với cùng đề. Lượt cũ vẫn còn trong Lịch sử. Làm lại cùng đề không gọi GPT.
- Các bài cũ từ phiên bản trước vẫn giữ nguyên nội dung. Đồng hồ mới chỉ bắt đầu khi bạn chủ động bấm hoặc nhập bài.

### Gợi ý trong lúc viết

Ngay khi bộ đề được tạo, ứng dụng đã lưu gợi ý cho cả Task 1 và Task 2. Gợi ý được ẩn mặc định. Bấm **Gợi ý** để xem bên cạnh khung viết, rồi **Ẩn gợi ý** để trở về đề. Thao tác này chỉ đổi giao diện, dùng được cả khi ngoại tuyến. Có thể bấm **Đọc lại đề bài** để xem câu hỏi và số liệu ngay trong bảng gợi ý. Khi mở lại từ Lịch sử hoặc làm lại cùng đề, bạn vẫn có các gợi ý ban đầu.

| Mục | Cách dùng |
| --- | --- |
| Ý tưởng | Task 1 có gợi ý Overview và nhóm số liệu theo hai đoạn thân bài. Task 2 có lập trường, lý do và ví dụ để phát triển luận điểm. |
| Paraphrase | Xem hai cách diễn đạt lại đề và cách tổ chức lại câu. |

Trong lúc làm bài, WriteLab không hiện danh sách từ vựng hoặc collocations. Các ô viết cũng tắt tự sửa và dự đoán chữ của WebKit trên phiên bản macOS có hỗ trợ. Cài đặt bàn phím của các ứng dụng khác vẫn giữ nguyên.

Nếu muốn hỏi thêm, nhập yêu cầu riêng và bấm **Gửi**, ví dụ *Có nên nhóm hai thành phố có mức tăng giống nhau?* hoặc *Cho tôi một ý phản biện dễ minh họa bằng ví dụ ở Việt Nam.* Bạn có thể chuyển giữa **Gợi ý ban đầu** và **Xem trả lời riêng**. Ứng dụng lưu câu trả lời riêng gần nhất bên cạnh gợi ý gốc.

Đề mẫu xe đạp có sẵn gợi ý ngoại tuyến cho cả hai Task. Với đề cũ chưa có gợi ý, WriteLab chỉ gọi GPT khi bạn chủ động bấm nút **Tạo gợi ý** riêng trong bảng đó.

### Hồ sơ giáo viên

Chọn **Cài đặt → Phong cách giáo viên (.md)** để tùy chỉnh lời giảng, từ nối, cụm từ hay gặp và ví dụ. Hồ sơ mặc định của cô An hướng đến band 7.0, ưu tiên ngôn ngữ rõ ràng, so sánh chính xác và các cách nối ý quen thuộc như *By contrast*, *For instance*, *That said* hoặc *On balance*. Khi đổi mục tiêu, GPT điều chỉnh độ phức tạp. Điểm bài gốc được đánh giá độc lập với sở thích diễn đạt của giáo viên.

Tệp đang dùng nằm ở `~/Library/Application Support/WriteLab/giao_vien.md`. Ứng dụng đọc lại tệp khi tạo đề, hỏi thêm hoặc chấm bài. Có thể khôi phục nội dung mặc định từ Cài đặt. Mẫu trong mã nguồn là `prompts/giao_vien.md`. Hướng dẫn cho từng thao tác nằm trong `prompts/goi_y.md` và `prompts/cham_bai.md`. Nếu chỉnh nội dung tệp cá nhân thì không cần đóng gói lại ứng dụng.

### Chỉnh tệp tạo đề

Chọn **Tạo đề mới → Chỉnh hướng dẫn tạo đề (.md)**, sửa và lưu. Có thể khôi phục mẫu mặc định trong cùng cửa sổ. Hoặc sửa trực tiếp tệp đang dùng bằng trình soạn thảo văn bản.

```text
~/Library/Application Support/WriteLab/tao_de.md
```

Khi mở lần đầu, ứng dụng sao chép mẫu từ `prompts/tao_de.md`. Những lần sau, ứng dụng đọc lại bản cá nhân mỗi khi tạo đề. Việc đóng gói lại không ghi đè bản cá nhân. Tệp `prompts/cham_bai.md` chứa tiêu chí và hướng dẫn chấm. Nếu sửa tệp chấm trong mã nguồn, hãy đóng gói lại để dùng thay đổi trong bản .app.

## 4. Đọc điểm và sửa bài

Bấm **Chấm bài** cho Task đang mở. Các lần chấm lưu độc lập. Chuyển sang Task còn lại và chấm tiếp để xem ước tính Writing chung.

| Mã | Nội dung |
| --- | --- |
| TA / TR | Task Achievement ở Task 1, Task Response ở Task 2 |
| CC | Coherence and Cohesion, tổ chức và liên kết ý |
| LX | Lexical Resource, lựa chọn và sử dụng từ vựng |
| GR | Grammatical Range and Accuracy, độ đa dạng và chính xác của ngữ pháp |

### Ghi chú ôn tập

Sau khi chấm, WriteLab mở tab **Ghi chú**. GPT tạo nội dung ôn tập cùng lượt chấm. Việc đọc lại, đánh dấu và sao chép ghi chú đều thực hiện trên máy.

| Nhóm | Cách ôn |
| --- | --- |
| Lỗi cần sửa | So sánh phần viết gốc với cách sửa và đọc lý do. Bấm tên đoạn bên cạnh mã tiêu chí để xem lỗi trong bài. |
| Từ vựng & collocations | Học từ, cụm từ và cách kết hợp từ theo chủ đề, kèm nghĩa, cách dùng bằng tiếng Việt và câu ví dụ tiếng Anh. |
| Ngữ pháp | Xem mẫu cấu trúc, lỗi dễ mắc và câu dùng đúng. Khi bài đã dùng tốt một cấu trúc, xem cách vận dụng lại. |

Đánh dấu ô bên trái mỗi dòng để theo dõi tiến độ. Dấu đã ôn được lưu riêng theo Task và lần chấm, kể cả khi bạn chấm lại cùng một bài. Mở **Lịch sử → Xem kết quả** rồi chọn lần chấm để ôn tiếp. **Sao chép tất cả** lấy cả ba nhóm cùng dấu đã ôn. Với kết quả cũ, bảng chỉ dùng dữ liệu có sẵn nên có thể thiếu một số ví dụ hoặc mục.

### Sửa bài theo tiêu chí

Trong **Sửa từng lỗi**, bấm mã tiêu chí để lọc, bấm cụm được tô màu để xem lý do và cách thay. **Thử thay trong bài** cho phép xem trước và hoàn tác. **Dùng làm bản nháp** chỉ thay nội dung đang viết sau khi bạn xác nhận. Những lỗi thiếu ý hoặc trích dẫn không khớp vẫn hiện trong danh sách nhưng không tự thay văn bản. Tab **Gợi ý nâng band** tóm tắt bước cải thiện cho từng tiêu chí. Tab cuối có bản viết lại bằng tiếng Anh và nút sao chép. Mục **Cụm từ nên học từ bài này** giải thích các cụm có trong bài viết lại.

Band mỗi Task là trung bình của bốn tiêu chí, làm tròn tới 0,5 gần nhất. Điểm Writing ước tính dùng trung bình chưa làm tròn của lần chấm mới nhất cho mỗi Task theo công thức `(Task 1 + 2 × Task 2) / 3`, sau đó làm tròn tới 0,5. Đây là cách ước tính khi luyện tập. Kết quả GPT có thể thay đổi và không bảo đảm điểm thi chính thức. Tham khảo [định dạng và tiêu chí IELTS Academic Writing](https://ielts.org/take-a-test/test-types/ielts-academic-test/ielts-academic-format-writing).

## 5. Tìm lại và sao lưu

**Lịch sử** hoặc **⌘Y** cho phép tìm theo tên, yêu cầu chủ đề, đề bài và nội dung đã viết, kể cả khi gõ tiếng Việt không dấu. Lọc bài chưa chấm, đã chấm hoặc đã chấm cả hai. Bấm **Viết tiếp** để mở nháp, **Xem kết quả** để mở bài đã chấm. Danh sách **Lần chấm** cho phép xem lại bản gốc ở từng lần nộp.

Thoát ứng dụng trước khi sao lưu. Trong Finder, nhấn **⇧⌘G** rồi mở `~/Library/Application Support/WriteLab/`. Chỉ sao chép `writing.sqlite3`, `tao_de.md` và `giao_vien.md`. Không chia sẻ hoặc chép thư mục `ChatGPT/` sang máy khác vì có thông tin phiên đăng nhập. Khi đổi máy, hãy đăng nhập lại. SQLite chứa bài và điểm ở dạng đọc được trên máy. API key lưu riêng. Khi có một cửa sổ đang dùng thư mục dữ liệu này, mở thêm bản Python hoặc .app sẽ đưa cửa sổ cũ lên trước. Để dùng bản mới sau khi cập nhật, thoát bằng **⌘Q** trước.

## 6. Chạy bằng Python với venv

Dùng Python 3.12 cho macOS. Chỉ cần thực hiện phần này khi muốn chạy hoặc sửa mã nguồn. Nếu đã có thư mục `.venv` trong dự án trên máy này, có thể chạy ngay lệnh cuối.

```zsh
cd "/Users/hopemachine/CN_Develop/ielts_writing"
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
.venv/bin/python main.py
```

### Cài 9Router riêng trên Mac khác

Chỉ cần bước này khi bạn muốn dùng bản 9Router do WriteLab khởi động trên một máy chưa cài thành phần này. Cần Node.js từ 20.18.1 và npm. Chạy từ thư mục dự án sau khi tạo venv.

```zsh
.venv/bin/python scripts/install_9router.py
```

Trình cài dùng npm để cài 9Router 0.6.5 và SQL.js theo phiên bản khóa trong `scripts/router/package-lock.json`. Thành phần này nằm trong `~/Library/Application Support/WriteLab-9Router/`, tách khỏi thư mục bài viết và các bản cài toàn hệ thống. Không chia sẻ thư mục này vì nó chứa cấu hình và phiên của nhà cung cấp. Khi thay vị trí Node.js, chạy lại lệnh trên rồi mở lại WriteLab.

## 7. Đóng gói lại thành .app

Trong thư mục dự án, chạy các lệnh sau. Script dùng PyInstaller, tạo biểu tượng macOS từ SVG, kiểm tra chữ ký cục bộ và chạy kiểm tra ngoại tuyến trên tệp thực thi.

```zsh
.venv/bin/python -m pip install -r requirements-build.txt
./scripts/build.sh
open dist/WriteLab.app
```

Đầu ra là `dist/WriteLab.app`. Bản build được ký ad hoc để dùng trên máy cá nhân. Chưa có chứng nhận phân phối Developer ID hoặc notarization của Apple.

Để cập nhật bản trong `~/Applications`, chạy lệnh sau từ thư mục dự án trên cùng ổ đĩa. Nếu WriteLab đang mở, trình cài đặt đợi bạn thoát bằng **⌘Q**. Hãy giữ Terminal mở đến khi có thông báo cài xong. Bản cũ được giữ trong thư mục dự phòng bên dưới `build/`. Nếu bạn đã chỉnh sửa hồ sơ giáo viên, trình cài đặt giữ nguyên nội dung đó.

```zsh
.venv/bin/python scripts/install.py
open "$HOME/Applications/WriteLab.app"
```

## 8. Kiểm thử và xử lý lỗi

```zsh
.venv/bin/python -m unittest discover -v
.venv/bin/python -m tests.native
dist/WriteLab.app/Contents/MacOS/WriteLab --self-check
```

Các lệnh trên không gọi API thật. Bài kiểm tra cửa sổ mở WebKit, dùng dữ liệu tạm và HTTP mô phỏng. Lệnh `.venv/bin/python -m tests.visual` chụp các màn hình mẫu trong thư mục tạm để kiểm tra bố cục.

- **Chưa thấy model sau đăng nhập**. Dùng **Làm mới model**. Nếu chưa cấp quyền dùng gói, đăng nhập lại và kiểm tra quyền trong trình duyệt. Nếu OpenAI báo tài khoản chưa đủ điều kiện, hãy kiểm tra tài khoản và không gian làm việc đã chọn.
- **Key không hợp lệ hoặc không có quyền**. Kiểm tra key và quyền truy cập model của dự án API. Thử chọn một GPT khác trong Cài đặt.
- **Hết hạn mức hoặc giới hạn tần suất**. Kiểm tra hạn mức API trước khi gửi lại. Ứng dụng không tự gửi lại yêu cầu bị lỗi.
- **Chưa có kết quả**. Chờ phản hồi hoặc bấm **Dừng chờ**. Yêu cầu đã gửi vẫn có thể được tính vào mức sử dụng. Bản nháp được lưu trước khi chấm.
- **Chưa lưu**. Kiểm tra dung lượng đĩa và cửa sổ WriteLab khác. Sao chép bài trước khi đóng nếu có xung đột phiên bản.

Tài liệu dành cho người sửa mã có [OpenAI Docs về Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses) và [hướng dẫn thiết lập OpenAI API](https://developers.openai.com/api/docs/quickstart).
