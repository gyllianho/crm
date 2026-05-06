# PRD — Event Website `foodtour.danangfoodmap.vn`

| | |
|---|---|
| **Version** | 0.2 (Draft) |
| **Last updated** | 2026-05-06 |
| **Owner** | TBD |
| **Status** | Draft — chờ review |
| **Parent product** | `danangfoodmap.vn` |

---

## 1. Tóm tắt

`foodtour.danangfoodmap.vn` là một **event-site** phục vụ riêng cho sự kiện food tour Đà Nẵng. Site **tái sử dụng UX/components** của `danangfoodmap.vn` nhưng chỉ load dữ liệu (banner, HTC, collection, quán food, quán OCOP) đã được gắn với event này.

User flow chính:

```
Login (email) → Home → Quán → Cart → VNPay
                              ├── Self pickup → Order detail (ID + ETA)
                              └── Delivery (OCOP) → C2C → Order detail (ID + shipper ETA)
```

---

## 2. Mục tiêu & Success metrics

| # | Goal | Metric | Target |
|---|------|--------|--------|
| G1 | Cung cấp entry point riêng cho event, không lẫn data với site chính | % user login + vào Home thành công | ≥ 95% |
| G2 | Cho phép user order & thanh toán online | % giao dịch VNPay thành công | ≥ 90% |
| G3 | Hỗ trợ self pickup và delivery (qua C2C) | % đơn delivery tạo C2C thành công | ≥ 95% |
| G4 | Track ongoing order dễ dàng | % user mở "Ongoing order" ≥ 1 lần / order | ≥ 80% |

---

## 3. Đối tượng người dùng

- Khách tham gia event food tour Đà Nẵng — du khách + người dân local.
- **Mobile-first**: ≥ 80% traffic dự kiến mobile.
- Yêu cầu login bằng email (chưa có guest checkout — xem Q1).

---

## 4. Scope

### 4.1 In scope (Phase 1)

- Login bằng email.
- 5 tabs: **Home / Map / OCOP / Attraction / Me**.
- Home: banner, HTC, collection, map preview, stores list (food + OCOP) — đều filter theo event.
- Order flow:
  - Food quán → self pickup only.
  - OCOP quán → self pickup hoặc delivery.
- Payment: VNPay.
- Delivery: gọi C2C API.
- Order detail screen với Order ID + ETA configurable.

### 4.2 Out of scope (Phase 1)

- Đăng ký tài khoản mới (giả định share user pool với `danangfoodmap.vn`, xem Q2).
- Rating / review quán.
- Voucher / promo code.
- Chat in-app với quán hoặc shipper.
- Auto refund (nếu cần thì manual qua admin).

---

## 5. Functional requirements

### 5.1 Authentication

| ID | Requirement |
|----|-------------|
| F1.1 | User đăng nhập bằng email. Cơ chế (password / OTP / magic link) — xem Q1. |
| F1.2 | Login thành công → redirect Home. |
| F1.3 | Session persist trên device, TTL **30 ngày** (đề xuất). |
| F1.4 | Truy cập trực tiếp URL khi chưa login → redirect Login. |

### 5.2 Bottom navigation (5 tabs)

Thứ tự đề xuất: **Home → Map → OCOP → Attraction → Me** (xem Q4).

#### 5.2.1 Home

- Banner carousel (event-specific).
- HTC ("Hôm Nay Có gì") — event-specific.
- Collection — event-specific.
- Map preview (mini, tap → tab Map).
- Stores list: food + OCOP, đã filter theo event.
- Layout tái sử dụng pattern hiện tại của `danangfoodmap.vn`.

#### 5.2.2 Map

- Hiển thị **HTML sơ đồ event** do Mai cung cấp (khác với map mặc định Google/Mapbox của site chính).
- Khả năng interactive (click marker → quán) — xem Q3.

#### 5.2.3 OCOP

- List quán OCOP **chỉ thuộc event này**.
- UI giống stores list ở Home, filter only OCOP.
- Tap item → menu quán đó.

#### 5.2.4 Attraction

- Dữ liệu attraction Đà Nẵng dùng chung, **không filter theo event**.
- UI tái sử dụng từ site chính.

#### 5.2.5 Me

- **Ongoing orders**: số đơn đã thanh toán nhưng chưa lấy / chưa giao xong.
  - Tap → list ongoing → tap order → Order detail.
- **Logout**.
- Thông tin user (tên, email, avatar) — đề xuất bổ sung.
- Saved payment methods — xem Q5.

### 5.3 Store types & order flows

#### 5.3.1 Food quán — self pickup only

```
Menu → Add to cart → Checkout (self pickup) → VNPay
  ├── Success → Order detail (Order ID, ETA = now + 10')
  └── Fail    → Quay lại cart, giữ items
```

| ID | Requirement |
|----|-------------|
| F3.1 | Food quán **chỉ** self pickup. |
| F3.2 | Menu: tên, ảnh, giá, available / sold-out. |
| F3.3 | ETA mặc định = `now + 10 phút`, **configurable per quán**. |
| F3.4 | Order detail: Order ID, ETA, items, total, status, info quán. |

#### 5.3.2 OCOP quán — self pickup hoặc delivery

```
Menu → Add to cart → Chọn (Self pickup | Delivery)
  Self pickup → VNPay
    └── Success → Order detail (Order ID, ETA = now + 10')

  Delivery → Nhập địa chỉ + SĐT người nhận → VNPay
    └── Success → Call C2C API
          ├── C2C OK   → Order detail (Order ID, shipper info, ETA từ C2C)
          └── C2C fail → Xử lý theo F3.8 (xem Q8)
```

| ID | Requirement |
|----|-------------|
| F3.5 | OCOP quán hỗ trợ cả 2 lựa chọn. |
| F3.6 | Delivery yêu cầu address + receiver phone. |
| F3.7 | VNPay success ⇒ gọi C2C API tạo đơn giao. |
| F3.8 | **Edge case**: VNPay đã trừ tiền, C2C tạo fail → đề xuất auto refund VNPay + notify user + alert admin (xem Q8). |
| F3.9 | Order detail (delivery): Order ID, shipper status, ETA C2C, tracking link nếu có. |

### 5.4 Order detail screen

Trường bắt buộc:

- Order ID (unique trong event).
- Status: `Paid` / `Preparing` / `Ready for pickup` / `Picked up` / `In delivery` / `Delivered` / `Cancelled`.
- ETA.
- Items + total.
- Info quán: tên, địa chỉ, SĐT.
- CTA "Liên hệ quán" (tel:).
- (Delivery) shipper info + tracking link C2C.

### 5.5 Payment — VNPay

- Redirect flow chuẩn VNPay.
- Callback:
  - **Success** → tạo order trong DB → (nếu OCOP delivery) gọi C2C.
  - **Fail** → giữ cart, show lỗi.
- Reconcile khi VNPay callback fail nhưng tiền đã trừ — xem Q7.
- Test environment & merchant setup — xem Q6.

---

## 6. Configuration (Admin)

| Config | Default | Scope |
|--------|---------|-------|
| ETA self pickup | 10 phút | Per quán |
| Event ID lọc data | TBD | Global cho site |
| Banner / HTC / Collection | — | Quản lý qua CMS hiện có, có filter theo event |
| Stores thuộc event | — | Tag/flag theo event ID |

---

## 7. Integrations

| System | Mục đích | Trạng thái |
|--------|----------|-----------|
| VNPay | Thanh toán | Cần xác nhận merchant cho event (chung hay tách) |
| C2C API | Tạo đơn delivery cho OCOP | **Cần spec đầy đủ** (endpoint, auth, retry, error code) |
| Auth service | Login email | Đề xuất dùng chung với `danangfoodmap.vn` |
| CMS / Admin | Banner, HTC, collection, stores | Cần thêm filter theo event |

---

## 8. Non-functional requirements

| Loại | Yêu cầu |
|------|---------|
| Mobile | Mobile-first, responsive |
| Performance | Home page LCP < 2.5s trên 4G |
| Availability | 99.5% trong thời gian event |
| Security | HTTPS bắt buộc; không lưu CVV; theo PCI scope của VNPay |
| Localization | Tiếng Việt (default); Tiếng Anh (nice to have) |

---

## 9. Open questions

| # | Area | Câu hỏi | Owner |
|---|------|---------|-------|
| Q1 | Auth | Login bằng email + password / OTP / magic link? | Mai |
| Q2 | Auth | Share user pool với `danangfoodmap.vn` hay tách riêng? | Mai |
| Q3 | Map | Sơ đồ HTML interactive không? Click marker ra quán detail? Khi nào có file? | Mai |
| Q4 | Nav | Thứ tự 5 tabs trên bottom nav? | Mai |
| Q5 | Me | Có lưu payment method (VNPay token) cho lần sau không? Phạm vi nào? | Mai |
| Q6 | VNPay | Sandbox đã có? Merchant ID dùng chung site chính hay tách? | Payment lead |
| Q7 | VNPay | Quy trình reconcile khi callback fail nhưng tiền đã trừ? | Payment lead |
| Q8 | C2C | VNPay OK nhưng C2C tạo đơn fail → auto refund / retry / manual? | Ops + C2C team |
| Q9 | Order | User có được tự cancel không? Trong khoảng thời gian nào? | Mai |
| Q10 | Notif | Push / email khi order ready / delivered? | Mai |
| Q11 | Menu | Multi-quantity & options (size, topping…) có support? | Mai |
| Q12 | Stock | Quán có tự update sold-out realtime không? | Ops |

---

## 10. Milestones

| Phase | Nội dung | Phụ thuộc |
|-------|----------|-----------|
| M1 | Spec final + C2C API contract + Map HTML | Mai, C2C team |
| M2 | Backend: event filter, order flow, VNPay, C2C integration | M1 |
| M3 | Frontend: 5 tabs, login, store detail, order detail | M1 |
| M4 | E2E test (VNPay sandbox + C2C staging) | M2, M3 |
| M5 | UAT & launch | M4 |

---

## 11. Appendix — User flow

```
[Login email]
     │
     ▼
[Home] ─┬─ [Map: event HTML]
        ├─ [OCOP: list quán OCOP event]
        ├─ [Attraction: shared DN]
        └─ [Me: ongoing orders, logout, payment methods?]
     │
     ▼
[Store detail / Menu]
     │
     ├── Food quán ──► Self pickup ──► VNPay ──► Order detail (ID + ETA 10')
     │
     └── OCOP quán ──► Self pickup ──► VNPay ──► Order detail (ID + ETA 10')
                  └─► Delivery    ──► VNPay ──► C2C API ──► Order detail (ID + shipper ETA)
```
