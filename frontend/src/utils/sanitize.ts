import DOMPurify from "dompurify";

export function sanitizeHtml(html: string): string {
  return DOMPurify.sanitize(html, { ALLOWED_TAGS: ["img", "br", "b", "i", "strong", "em", "p", "div", "span"], ALLOWED_ATTR: ["src", "style", "alt", "width", "height", "max-width"] });
}
