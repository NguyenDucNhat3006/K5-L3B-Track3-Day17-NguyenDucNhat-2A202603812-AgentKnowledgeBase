# Báo cáo Lab Day 17 — Agent Knowledge Base

**Họ tên** Nguyễn Đức Nhật · **MSSV** 2A202603812\
**Provider và model** OpenRouter qua `LLM_PROVIDER=openai`. Cả hai tier dùng `z-ai/glm-5.3-flash:floor`, reasoning `minimal`.

## 0. Đọc repo

Benchmark dùng cùng 25 câu, model và rubric. Các hệ RAG dùng chung bộ sinh đáp án, với ngữ cảnh do từng phương pháp truy xuất. `closed_book` hỏi cùng model mà không cấp tài liệu. `llm.imap()` cộng usage của worker vào bộ đếm của thread gọi. Benchmark chốt usage của hệ thống trước khi gọi judge.

Mỗi trang lưu `url`, `title`, `section`, `prev`, `next`, `links`, `symbols` và Markdown. Slug lấy từ tên tệp. `prev/next` mô tả thứ tự điều hướng. `follow_links` dùng `links` và `next`. Graph tạo `NEXT`, `LINKS_TO` và `MENTIONS` từ `next`, `links` và `symbols`.

Có 13 single-hop, 4 multi-hop, 3 cross-component, 2 aggregation, 2 unanswerable và 1 conflict. Giả thuyết là flat dễ thiếu bằng chứng ở câu cần ghép nhiều trang hoặc nhận diện mâu thuẫn.

## 1. Khảo sát corpus

| Section | Trang | Section | Trang |
|---|---:|---|---:|
| about | 5 | installing | 10 |
| basics | 8 | integrations | 6 |
| best-practices | 7 | site | 1 |
| examples | 13 | timeline-js | 24 |
| features | 12 | timeline-react | 21 |
| graph-nexus | 3 | **Tổng** | **110** |

Dài nhất là `graph-nexus-timeline-js-api` (41.246 ký tự Markdown), ngắn nhất là `examples-teammessages` (105). Symbol phổ biến theo số trang là `Chart.load` (12), `Chart.layout` (10), `Chart.foreground` (8).

Chuyển Markdown về chữ thường, tách bằng `[a-z0-9]+` và tạo tập cụm 5 token liên tiếp. So mỗi cặp một lần với Jaccard ≥ 0,5, bỏ cặp có hợp rỗng. Có 17 cặp gần trùng, gồm 16 cặp khác section. Hai bản Timeline JS và React giống nhau có thể chiếm nhiều vị trí top-k. Q11 lại cần giữ các trang đưa ra hai tuyên bố đối lập về PDFKit.

## 2. Chunking, BM25, flat RAG

BM25, tắt embedding. Mỗi ô là số trang gold khác nhau trong top-6 chunk trên tổng số gold. Slug lược tiền tố `graph-nexus-`.

| Câu | Gold page | Fixed | Heading |
|---|---|---:|---:|
| q01 | integrations-webgl | 1/1 | 1/1 |
| q04 | basics-combos, basics-layout-basics | 2/2 | 2/2 |
| q06 | features-self-links, features-graph-centrality | 2/2 | 2/2 |
| q09 | basics-map-mode, basics-combos | 1/2 | 1/2 |
| q10 | features-3d-view, basics-map-mode | 1/2 | 1/2 |
| q11 | features-pdf-export, about-security, integrations-third-party-libraries | 2/3 | 3/3 |

Trên 23 câu có gold, fixed tìm đủ ở 19 câu và heading ở 20 câu, nhờ q11. Breadcrumb đưa tên chủ đề vào chunk có nội dung nhắc gián tiếp. Tách camelCase giúp “WebGL support” khớp với `GraphNexus.webGLSupport()`.

## 3. Agentic loop

| Câu | Bước và hành động sau search ban đầu | Lý do dừng | Flat → agentic (lời gọi, token vào/ra) |
|---|---|---|---|
| q01 | 1 · `answer` | Judge thấy đủ bằng chứng | 1, 544/32 → 2, 868/55 |
| q24 | 4 · `search` ×3 → `follow_links` từ trang cài đặt | Hết bước, vẫn thiếu giá license | 1, 900/9 → 5, 6.163/260 |
| q25 | 1 · `search("Svelte")` | Thêm 0 mục evidence | 1, 824/9 → 2, 1.186/148 |

Trace phát lại từ cache của lượt chính thức. Q24 có danh sách liên kết mới ở bước cuối và từ chối trả lời vì thiếu bằng chứng. Agentic dùng trung bình 2,3 lời gọi/câu, so với 1,0 của flat.

## 4. Compiled wiki

Wiki có 22 chủ đề và 18 dòng được đánh dấu mâu thuẫn hoặc cần xem lại. Dòng dưới lấy nguyên văn từ `data/wiki/export.md`.

> CONFLICT: PDF export needs no dependency because the PDF writer is built into Nexus [graph-nexus-features-pdf-export] vs PDF export in Nexus uses PDFKit and can also use SVG-to-PDFKit [graph-nexus-integrations-third-party-libraries]

Trang PDF Export ghi bộ ghi PDF có sẵn. Trang Third-party Libraries ghi dùng PDFKit và có thể dùng SVG-to-PDFKit. [PDF Export](data/raw/graph-nexus-features-pdf-export.md#L20) · [Third-party Libraries](data/raw/graph-nexus-integrations-third-party-libraries.md#L25)

Index wiki tốn **0,0132 USD**, 132 lời gọi, 217.916/66.483 token vào/ra.

## 5. Knowledge graph

**1.177 node** gồm Symbol 266, Feature 223, Option 144, Value 131, Page 110, Method 79, Library 71, Component 65, Mode 42, Event 24, Section 11 và Object 11.

| Lớp | Cạnh | Số theo quan hệ |
|---|---:|---|
| Deterministic | 1.242 | MENTIONS 434, LINKS_TO 347, MEMBER_OF 256, IN_SECTION 110, NEXT 95 |
| LLM | 1.046 | PART_OF 291, CONFIGURED_BY 245, REQUIRES 226, DEFAULT_IS 93, ALTERNATIVE_TO 74, INCOMPATIBLE_WITH 62, IGNORES 33, REPLACED_BY 22 |
| Derived | 2.310 | MENTIONED_IN 1.382, RELATED 928 |

Phát lại bộ lọc trên 1.071 triple thô từ cache. Có 24 mục sai schema (**2,24%**), 0 mục sai quan hệ ontology và 1 mục sai evidence (**0,09%**). Chín trường type lạ được chuẩn hóa. Index graph tốn **0,0101 USD**, 110 lời gọi và 137.714/63.407 token vào/ra. [Chi phí index](out/index_costs.json)

- Ba triple hữu ích là `map mode → REQUIRES → Leaflet.js`, `3D view → INCOMPATIBLE_WITH → map mode` và `PDF chart export → REQUIRES → PDFKit`. Triple cuối là tuyên bố riêng của trang Security. [Map Mode](data/raw/graph-nexus-basics-map-mode.md) · [3D View](data/raw/graph-nexus-features-3d-view.md) · [Security](data/raw/graph-nexus-about-security.md#L27)
- Triple sai lọt qua là `3D view → REQUIRES → Organic`. Evidence có trên trang nhưng Organic chỉ là một lựa chọn bố cục. Bộ lọc kiểm tra được đoạn trích, còn quan hệ “bắt buộc” là suy diễn. [Ví dụ 3D](data/raw/examples-view3d.md#L16)

## 6. GraphRAG

Flat top-6 ở q11 chứa ba trang gold cùng Architecture, trang tổng quan Graph Nexus và Chart Export. Với 2 hop và ngưỡng hub 40, graph chạm **261 node, 657 cạnh, 66 trang**, gồm cả 6 trang của flat. Trong 60 trang chỉ graph chạm tới có Using Nexus with Rollup, Nexus API Index, Map Mode và Loading Data. Cả bốn cũng nằm trong ngữ cảnh đã dùng để trả lời. Cả hai hệ đạt 3/3 recall nhưng chỉ được **0,5** vì chọn phía PDFKit.

Bỏ hub cut-off làm tăng lên **486 node, 1.645 cạnh, 102 trang**. Cả ba gold vẫn có trong ngữ cảnh. Câu trả lời tiếp tục bỏ qua mâu thuẫn và đạt **0,5** khi chấm lại.

## 7. Benchmark

| Hệ | Accuracy | Recall | Giây/câu | LLM calls | Token vào/ra | USD/câu | Lỗi |
|---|---:|---:|---:|---:|---:|---:|---:|
| closed_book | 28% | 0% | 3,53 | 1,0 | 52/242 | 0,0000 | 0 |
| flat | 90% | 93% | 2,07 | 1,0 | 1.004/76 | 0,0000 | 0 |
| agentic | 88% | 92% | 5,98 | 2,3 | 2.175/150 | 0,0001 | 0 |
| wiki | 88% | 98% | 2,91 | 1,0 | 2.733/77 | 0,0001 | 0 |
| graph | 88% | 90% | 2,84 | 1,0 | 2.458/72 | 0,0001 | 0 |
| hybrid | 90% | 98% | 2,68 | 1,0 | 2.532/73 | 0,0001 | 0 |

Agentic dẫn single-hop (**96%**) và cùng wiki dẫn aggregation (**100%**). Flat, graph và hybrid cùng dẫn cross-component (**100%**) và multi-hop (**88%**). Flat, wiki, graph và hybrid đạt **100%** ở unanswerable. Wiki là hệ duy nhất đạt **1,0** ở q11 nhờ nêu cả hai phía. Flat, graph và hybrid đạt recall **1,0** ở q11 nhưng chỉ được **0,5**. [Kết quả chính thức](out/benchmark.md)

**Bootstrap theo cặp.** Sắp ID từ q01 đến q25, lấy lại 25 ID có hoàn lại 1.000 lần với `np.random.default_rng(17)`, mỗi lượt dùng cùng ID cho hai hệ. Lấy phân vị 2,5% và 97,5% bằng nội suy tuyến tính. Khoảng 95% so với flat, tính bằng điểm phần trăm, là wiki **[−16, +10]**, graph **[−14, +6]**, hybrid **[−8, +8]**, agentic **[−10, +6]**. Cả bốn khoảng đều chứa 0.

**Hòa vốn.** Với chi phí index `I`, số câu hòa vốn là `I / (cost_flat − cost_indexed)` khi mẫu số dương. Trung bình USD/câu từ các dòng kết quả là 0,0000412 cho flat, 0,0001040 cho wiki và 0,0000940 cho graph. Theo số liệu này, wiki và graph không hòa vốn so với flat.

**Chấm tay.** Đã đối chiếu 5 ID khác nhau, đồng ý **4/5** về điểm. Flat q01 (1,0) gọi đúng API. Flat q11 (0,5) bỏ một phía. Hybrid q07 (0,5) thiếu betweenness. Flat q17 (1,0) trả lời đúng cả hai ý được hỏi: có thể đưa tính năng beta lên production và thay đổi API có thể ảnh hưởng khi nâng cấp. Với agentic q25, mình chấm 1,0 vì đáp án nêu rõ tài liệu thiếu hướng dẫn Svelte và các lệnh cài đặt chung có trong nguồn. Judge chấm 0,5 vì cho rằng lệnh bị bịa. Phần nhắc React vẫn dư thừa. [WebGL](data/raw/graph-nexus-integrations-webgl.md#L31) · [Centrality](data/raw/graph-nexus-features-graph-centrality.md#L28) · [Aggregate Links](data/raw/graph-nexus-features-aggregate-links.md#L16) · [Chính sách beta](data/raw/graph-nexus-about-alpha-beta-features.md#L28) · [Timeline Getting Started](data/raw/graph-nexus-timeline-js-getting-started.md#L66)

Giới hạn gồm một lượt chạy, 25 câu, chỉ một câu conflict và judge dùng cùng model với bộ sinh. Judge có thể ưu ái câu trả lời có lối diễn đạt giống đầu ra của chính model, chấm cao hơn người đánh giá độc lập dù câu trả lời thiếu một ý trong đáp án chuẩn. Chi phí dùng giá tham chiếu 0,0356/0,0815 USD mỗi triệu token vào/ra và loại chi phí judge.

## 8. Khuyến nghị

Với bộ tài liệu SDK tương tự, mình chọn flat RAG dùng heading và BM25 làm mặc định. Nó đạt 90% accuracy và có độ trễ thấp nhất trong sáu hệ. Nếu xử lý mâu thuẫn là yêu cầu quan trọng, mình sẽ đánh giá wiki trên nhiều câu conflict vì q11 mới là một trường hợp. Mình sẽ cân nhắc graph khi lợi ích trên câu hỏi thực tế đủ bù chi phí index và truy vấn.
