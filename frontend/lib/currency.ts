export function formatCny(value: number) {
  return new Intl.NumberFormat("zh-CN", {
    style: "currency",
    currency: "CNY",
    maximumFractionDigits: 0,
  }).format(value);
}

export function formatCnyDetailed(value: number) {
  return new Intl.NumberFormat("zh-CN", {
    style: "currency",
    currency: "CNY",
    maximumFractionDigits: 2,
  }).format(value);
}

export function formatCnyAxis(value: number) {
  if (Math.abs(value) >= 10000) {
    return `¥${(value / 10000).toFixed(0)}万`;
  }
  return `¥${Number(value).toLocaleString("zh-CN")}`;
}
