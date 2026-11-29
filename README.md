# VBrobot Community

[![Community CI](https://github.com/nguyenthanhhoan/vbrobot-community/actions/workflows/ci.yml/badge.svg)](https://github.com/nguyenthanhhoan/vbrobot-community/actions/workflows/ci.yml) [![Community Pages](https://github.com/nguyenthanhhoan/vbrobot-community/actions/workflows/pages.yml/badge.svg)](https://github.com/nguyenthanhhoan/vbrobot-community/actions/workflows/pages.yml)

**Website / Trang chủ:** https://nguyenthanhhoan.github.io/vbrobot-community/

Public, clean-room robotics SDK and SIL simulation. / SDK cộng đồng và mô phỏng robot SIL.

## Quick start / Bắt đầu

```sh
python -m pip install ./sdk
vbrobot-community new-plugin my-plugin
vbrobot-community validate my-plugin
vbrobot-community run my-plugin --trust-local --ticks 10 --seed 42
```

Python 3.10+. Only use --trust-local for code you trust. It runs with your user permissions and is not an OS security boundary. Default execution is denied. No physical robot control is supported.

Chỉ dùng --trust-local với mã tin cậy. Plugin chạy với quyền người dùng; đây không phải ranh giới bảo mật. Mặc định từ chối thực thi. Không hỗ trợ điều khiển robot vật lý.

[Website](https://nguyenthanhhoan.github.io/vbrobot-community/) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

License: Apache-2.0 (public repository only).
