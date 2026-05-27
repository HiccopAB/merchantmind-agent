import type {
  ActionTask,
  CustomerSegment,
  DashboardData,
  ImageInsight,
  ProductDiagnosis,
  Recommendation,
  ReportData,
  ReviewAnalysis,
  SearchResult,
} from "@/lib/types";

export const mockDashboard: DashboardData = {
  total_revenue: 217780,
  total_orders: 3680,
  average_order_value: 59.18,
  average_review_score: 4.08,
  negative_review_rate: 0.214,
  delayed_delivery_rate: 0.176,
  high_risk_products: [
    {
      product_id: "cat-furniture",
      product_name: "furniture_decor",
      category: "furniture_decor",
      revenue: 115000,
      units_sold: 870,
      average_review_score: 3.6,
      negative_review_rate: 0.29,
      stock_qty: 42,
      risk_score: 88,
    },
    {
      product_id: "cat-electronics",
      product_name: "electronics",
      category: "electronics",
      revenue: 76000,
      units_sold: 390,
      average_review_score: 3.8,
      negative_review_rate: 0.22,
      stock_qty: 18,
      risk_score: 64,
    },
  ],
  pending_actions: [
    {
      id: "act-furniture-images",
      priority: "high",
      title: "优化 furniture_decor 商品主图和配送承诺",
      source: "Sales + Review + Image Agent",
      reason: "该类目销售排名靠前，但评分低于全店均值。",
    },
    {
      id: "act-logistics-ba-rj",
      priority: "high",
      title: "调整 BA / RJ 地区配送承诺",
      source: "Logistics Agent",
      reason: "两个地区的延迟配送率明显高于平均水平。",
    },
  ],
  revenue_trend: [
    { date: "周一", revenue: 24200 },
    { date: "周二", revenue: 31800 },
    { date: "周三", revenue: 28600 },
    { date: "周四", revenue: 42100 },
    { date: "周五", revenue: 38600 },
    { date: "周六", revenue: 49500 },
    { date: "周日", revenue: 53100 },
  ],
  top_categories: [
    { category: "health_beauty", revenue: 128000 },
    { category: "furniture_decor", revenue: 115000 },
    { category: "watches_gifts", revenue: 98000 },
    { category: "electronics", revenue: 76000 },
    { category: "sports", revenue: 59000 },
  ],
  negative_review_causes: [
    { name: "配送延迟", value: 32 },
    { name: "商品不符", value: 21 },
    { name: "包装破损", value: 18 },
    { name: "服务问题", value: 12 },
  ],
  executive_summary: [
    "furniture_decor 销量高但评分偏低，需要优先排查商品描述和配送破损问题。",
    "health_beauty 评分稳定，适合作为下周重点推广类目。",
    "BA / RJ 地区配送延迟率高，建议调整预计送达时间。",
  ],
  data_source: "mock",
};

export const mockProducts: ProductDiagnosis[] = [
  {
    id: "p-furniture",
    category: "furniture_decor",
    product: "家具装饰类目",
    revenue: "?14.95?",
    orders: 870,
    avg_score: 3.6,
    negative_review_rate: 0.31,
    risk_level: "High",
    suggested_action: "优化主图 + 调整配送承诺",
    evidence: {
      orders: 870,
      review_count: 126,
      negative_review_count: 39,
      is_high_sales: true,
      is_high_sales_low_score: true,
      negative_keywords: ["broken", "late delivery", "different from picture"],
    },
  },
  {
    id: "p-health",
    category: "health_beauty",
    product: "健康美妆类目",
    revenue: "?16.64?",
    orders: 980,
    avg_score: 4.5,
    negative_review_rate: 0.08,
    risk_level: "Low",
    suggested_action: "继续推广",
    evidence: { orders: 980, review_count: 180, negative_review_count: 14, is_high_sales: true },
  },
  {
    id: "p-watches",
    category: "watches_gifts",
    product: "腕表礼品类目",
    revenue: "?12.74?",
    orders: 430,
    avg_score: 4.3,
    negative_review_rate: 0.1,
    risk_level: "Low",
    suggested_action: "高客单活动",
    evidence: { orders: 430, review_count: 86, negative_review_count: 9, is_high_sales: true },
  },
  {
    id: "p-electronics",
    category: "electronics",
    product: "电子产品类目",
    revenue: "?9.88?",
    orders: 390,
    avg_score: 3.8,
    negative_review_rate: 0.22,
    risk_level: "Medium",
    suggested_action: "复盘配送成本",
    evidence: { orders: 390, review_count: 73, negative_review_count: 16, is_high_sales: false },
  },
];

export const mockReviewAnalysis: ReviewAnalysis = {
  causes: [
    { name: "配送延迟", key: "delivery_delay", value: 32, count: 32, evidence: { matched_keywords: ["late", "delayed"] } },
    { name: "商品不符", key: "product_mismatch", value: 21, count: 21, evidence: { matched_keywords: ["different", "picture"] } },
    { name: "包装破损", key: "package_damage", value: 18, count: 18, evidence: { matched_keywords: ["broken", "damaged"] } },
    { name: "服务问题", key: "service_issue", value: 12, count: 12, evidence: { matched_keywords: ["service", "response"] } },
  ],
  keywords: ["broken", "late delivery", "different from picture", "damaged package", "slow response", "missing part"],
  keyword_evidence: [
    { keyword: "broken", count: 12 },
    { keyword: "late delivery", count: 10 },
    { keyword: "different from picture", count: 8 },
    { keyword: "damaged package", count: 7 },
  ],
  typical_reviews: [
    {
      id: "rv-1",
      product: "木质茶几",
      score: 1,
      cause: "包装破损",
      comment: "Package arrived broken and the tabletop corner was damaged.",
      evidence: { order_id: "mock-001", product_id: "mock-furniture", matched_keywords: ["broken", "damaged"] },
    },
    {
      id: "rv-2",
      product: "办公椅",
      score: 2,
      cause: "商品不符",
      comment: "The color and texture look different from the picture.",
      evidence: { order_id: "mock-002", product_id: "mock-chair", matched_keywords: ["different", "picture"] },
    },
    {
      id: "rv-3",
      product: "墙面装饰套装",
      score: 2,
      cause: "配送延迟",
      comment: "Late delivery and tracking did not update for days.",
      evidence: { order_id: "mock-003", product_id: "mock-wall", matched_keywords: ["late", "delivery"] },
    },
  ],
  attribution: [
    "差评主要集中在配送延迟、商品图片与实物不一致、包装破损三个环节。",
    "furniture_decor 类目的低分评论与大件配送和主图表达不清高度相关。",
    "服务问题占比相对较低，但与延迟配送叠加时更容易触发 1-2 星评价。",
  ],
  reply_template:
    "您好，非常抱歉这次配送体验没有达到预期。我们已经记录该订单的物流延迟情况，并会反馈给配送环节。后续我们会优化发货时效和物流跟踪提醒。",
  evidence: { total_reviews: 240, negative_reviews: 51 },
};

export const mockCustomerSegments: CustomerSegment[] = [
  {
    id: "high_value_users",
    segment: "高价值用户",
    users: 426,
    definition: "最近购买、高频、高金额",
    suggested_action: "会员券 + 新品优先体验",
    evidence: { sample_customer_ids: ["c001", "c008"], avg_recency_days: 8, avg_frequency: 3.1, avg_monetary: 236.4 },
  },
  {
    id: "sleeping_users",
    segment: "沉睡用户",
    users: 812,
    definition: "90 天以上未复购",
    suggested_action: "召回券 + 限时折扣",
    evidence: { sample_customer_ids: ["c019", "c022"], avg_recency_days: 96, avg_frequency: 1.2, avg_monetary: 58.2 },
  },
  {
    id: "new_users",
    segment: "新用户",
    users: 536,
    definition: "首次购买或注册 30 天内",
    suggested_action: "首购后关怀 + 组合推荐",
    evidence: { sample_customer_ids: ["c030", "c031"], avg_recency_days: 6, avg_frequency: 1, avg_monetary: 49.5 },
  },
  {
    id: "price_sensitive_users",
    segment: "价格敏感用户",
    users: 690,
    definition: "折扣订单占比高、客单价敏感",
    suggested_action: "满减券 + 捆绑销售",
    evidence: { sample_customer_ids: ["c011", "c014"], avg_recency_days: 22, avg_frequency: 1.7, avg_monetary: 41.8 },
  },
];

export const mockRecommendations: Recommendation[] = [
  {
    id: "rec-health",
    type: "商品推广推荐",
    target: "health_beauty",
    reason: "销量高、评分高、配送稳定，适合继续投放。",
    source_agent: "Recommendation Agent",
    priority: "High",
  },
  {
    id: "rec-furniture",
    type: "商品优化推荐",
    target: "furniture_decor",
    reason: "销量靠前但评分低，应先优化详情页图片与配送承诺。",
    source_agent: "Decision Agent",
    priority: "High",
  },
  {
    id: "rec-sleeping",
    type: "用户召回推荐",
    target: "沉睡用户",
    reason: "90 天未复购用户占比偏高，适合用限时券降低流失。",
    source_agent: "Customer Agent",
    priority: "Medium",
  },
  {
    id: "rec-bundle",
    type: "捆绑销售推荐",
    target: "Protein Bar + Vitamin Gummies",
    reason: "健康类商品购买路径相近，可提升客单价。",
    source_agent: "Marketing Agent",
    priority: "Medium",
  },
  {
    id: "rec-content",
    type: "内容生产推荐",
    target: "家具类商品主图刷新",
    reason: "差评多次出现 different from picture，建议生成清晰对比图。",
    source_agent: "Image Insight Agent",
    priority: "High",
  },
];

export const mockImages: ImageInsight[] = [
  { id: "img-001", image: "img_001.jpg", product: "Protein Bar", quality_score: 82, issue: "正常", suggested_action: "保留" },
  { id: "img-002", image: "img_002.jpg", product: "Furniture", quality_score: 46, issue: "模糊 / 偏暗", suggested_action: "替换主图" },
  { id: "img-003", image: "img_003.jpg", product: "Snack", quality_score: 52, issue: "文字过多", suggested_action: "减少文字" },
  { id: "img-004", image: "img_004.jpg", product: "Shoes", quality_score: 65, issue: "重复图片", suggested_action: "移除重复图" },
];

export const mockActions: ActionTask[] = [
  {
    id: "task-furniture",
    priority: "High",
    title: "优化 furniture_decor 详情页和主图",
    reason: "销量排名第 2，但评分低于全店均值，差评集中在商品不符和破损。",
    source_agent: "Sales + Review + Image Agent",
    status: "Open",
  },
  {
    id: "task-logistics",
    priority: "High",
    title: "调整 BA / RJ 地区配送承诺",
    reason: "两个地区延迟配送率明显高于平均值，影响低分评价。",
    source_agent: "Logistics Agent",
    status: "Open",
  },
  {
    id: "task-customer",
    priority: "Medium",
    title: "为沉睡用户生成召回券活动",
    reason: "近 90 天未复购用户占比偏高，可用限时券降低流失。",
    source_agent: "Customer + Marketing Agent",
    status: "Draft",
  },
];

export const mockSearchResult: SearchResult = {
  query: "找出销量高但评分低的商品",
  intent: "product_risk_search",
  answer:
    "系统识别出 8 个高销量低评分商品/类目，其中 furniture_decor 风险最高。该类目订单量排名靠前，但平均评分低于全店均值，差评中多次出现 broken、late delivery、different from picture 等问题。建议优化详情页图片、调整配送承诺，并暂缓低评分 SKU 的广告投放。",
  evidence: [
    { metric: "类目销售额排名", value: "#2", insight: "furniture_decor 销量靠前，但评论风险同步升高。" },
    { metric: "平均评分", value: "3.6", insight: "低于全店均值 4.08。" },
    { metric: "差评原因", value: "broken / late delivery", insight: "破损和延迟配送在低分评论中重复出现。" },
  ],
  suggested_actions: [
    "优化 furniture_decor 主图与详情页中的材质、尺寸表达。",
    "调整 BA / RJ 地区预计送达时间。",
    "暂停低评分 SKU 的广告投放，等待详情页修复后恢复。",
  ],
};

export const mockReport: ReportData = {
  markdown: `# MerchantMind Agent 本周经营报告

## 1. 本周经营摘要
本周 GMV 保持增长，health_beauty 与 furniture_decor 是主要销售贡献类目。furniture_decor 虽然销量高，但评分低于全店均值，需要优先处理。

## 2. 核心指标
- 总销售额：?28.31?
- 总订单数：3,680
- 平均客单价：?76.93
- 平均评分：4.08
- 差评率：21.4%

## 3. 商品诊断
furniture_decor 风险最高，差评集中在破损、实物不符和延迟配送。health_beauty 评分稳定，适合作为下周推广重点。

## 4. 差评归因
主要原因包括配送延迟、商品不符、包装破损和服务问题。

## 5. 用户分层
高价值用户适合会员券和新品优先体验；沉睡用户适合召回券和限时折扣。

## 6. 推荐策略
继续推广 health_beauty，暂停低评分 furniture SKU 广告，启动沉睡用户召回活动。

## 7. 图片问题
部分 furniture 商品主图偏暗、模糊，并与真实商品存在表达差异。

## 8. 下周行动计划
1. 优化 furniture_decor 详情页与主图。
2. 调整 BA / RJ 地区配送承诺。
3. 生成沉睡用户召回券文案。
4. 对低评分商品建立复盘任务。
`,
};
