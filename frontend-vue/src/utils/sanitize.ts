// ★ 从 React 项目直接复制，纯 DOMPurify 封装，无框架依赖
import DOMPurify from "dompurify";

export function sanitizeHtml(html: string): string {
  return DOMPurify.sanitize(html, { ALLOWED_TAGS: ["img", "br", "b", "i", "strong", "em", "p", "div", "span"], ALLOWED_ATTR: ["src", "style", "alt", "width", "height", "max-width"] });
}
