# Contributing / Đóng góp

1. Fork this public repository and create a branch.
2. Create a plugin with the community CLI under plugins/.
3. Validate the manifest and source; test only your own trusted code using --trust-local.
4. Include tests or test vectors and document capabilities.
5. Open a pull request. CI runs on disposable GitHub-hosted runners.
6. The owner reviews and merges accepted changes; Pages rebuilds the catalog.

Không đưa mã nguồn, dữ liệu, thông tin xác thực hoặc tài liệu nội bộ của bất kỳ hệ thống private nào vào repository này. Không bổ sung giao tiếp phần cứng. Không chạy plugin chưa tin cậy trên máy cá nhân.

Never include private implementation details, credentials or hardware adapters. Static validation is not a security boundary.
