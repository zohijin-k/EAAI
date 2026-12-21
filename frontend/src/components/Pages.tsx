import { useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { Icon } from "./Icon";

// The browser's column layout breaks text at line boundaries. Keep the viewport
// still and switch only the visible column, even for variable-length API text.
export function Pages({ children }: { children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);
  const [page, setPage] = useState(0);
  const [count, setCount] = useState(1);
  useLayoutEffect(() => {
    const el = ref.current!;
    function measure() {
      if (!el.clientWidth) return;
      const stride = el.clientWidth + parseFloat(getComputedStyle(el).columnGap);
      const total = 1 + Math.max(0, Math.round((el.scrollWidth - el.clientWidth) / stride));
      setCount(total);
      const current = Math.min(page, total - 1);
      if (current !== page) setPage(current);
      el.scrollLeft = current * stride;
    }
    const observer = new ResizeObserver(measure);
    observer.observe(el);
    const mutations = new MutationObserver(measure);
    mutations.observe(el, { childList: true, subtree: true, characterData: true });
    measure();
    return () => {
      observer.disconnect();
      mutations.disconnect();
    };
  }, [page]);
  return (
    <div className="pages">
      <div
        ref={ref}
        className="sheets"
        onFocusCapture={(e) => {
          const el = e.currentTarget;
          const dx =
            e.target.getBoundingClientRect().left - el.getBoundingClientRect().left + el.scrollLeft;
          const index = Math.floor(
            (dx + 1) / (el.clientWidth + parseFloat(getComputedStyle(el).columnGap)),
          );
          if (index >= 0 && index < count && index !== page) setPage(index);
        }}
      >
        {children}
      </div>
      {count > 1 && (
        <div className="pager">
          <button type="button" onClick={() => setPage(page - 1)} disabled={!page}>
            <Icon name="right" size={15} />
            이전
          </button>
          <span aria-live="polite">
            {page + 1} / {count}
          </span>
          <button type="button" onClick={() => setPage(page + 1)} disabled={page >= count - 1}>
            다음
            <Icon name="right" size={15} />
          </button>
        </div>
      )}
    </div>
  );
}
