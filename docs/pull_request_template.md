👉 Vui lòng đọc kỹ [Hướng dẫn đóng góp (Contributing Guidelines)](https://github.com/NotJimmy97/crm-with-multi-agent-system/blob/main/CONTRIBUTING.md) trước khi gửi Pull Request.

---

## Danh Sách Kiểm Tra Trước Khi Gửi PR (PR Checklist)

*Đánh dấu [x] vào các ô phù hợp:*

- [ ] Đã chạy toàn bộ unit tests và vượt qua 100%:
    ```bash
    python manage.py test tests/ --noinput
    ```
- [ ] Thay đổi nhỏ/tài liệu không yêu cầu chạy test code.
- [ ] Đảm bảo gửi yêu cầu kéo từ một nhánh tính năng/sửa lỗi riêng biệt (`feature/...` hoặc `fix/...`). Không gửi trực tiếp từ nhánh `main` cá nhân!
- [ ] Đã cung cấp tiêu đề rõ ràng và phần mô tả súc tích về các thay đổi được thực hiện.
- [ ] Mỗi PR chỉ tập trung giải quyết một vấn đề duy nhất để thuận tiện cho việc review và merge mã nguồn.
- [ ] Tài liệu hướng dẫn liên quan đã được cập nhật đồng bộ với thay đổi mới.

## Các Mục Bổ Sung (Khi Áp Dụng)

- [ ] Đã đính kèm mã số Issue liên quan trong phần mô tả hoặc tiêu đề PR (ví dụ: `Closes #12`).
- [ ] Đã đính kèm ảnh chụp màn hình kiểm chứng kết quả giao diện hoặc luồng chạy.
- [ ] Đã bổ sung các test cases mới tương ứng với tính năng vừa viết.

---

❤️ Cảm ơn sự đóng góp quý báu của bạn cho dự án **crm-with-multi-agent-system**!
