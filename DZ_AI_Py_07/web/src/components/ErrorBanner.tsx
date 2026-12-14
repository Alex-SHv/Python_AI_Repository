import type { ReactNode } from "react";

interface Props {
  title?: string;
  children: ReactNode;
  onRetry?: () => void;
}

export function ErrorBanner({ title = "Ошибка", children, onRetry }: Props) {
  return (
    <div className="error-banner" role="alert">
      <div>
        <strong>{title}</strong>
        <div>{children}</div>
      </div>
      {onRetry && (
        <button type="button" className="btn btn--ghost" onClick={onRetry}>
          Повторить
        </button>
      )}
    </div>
  );
}
