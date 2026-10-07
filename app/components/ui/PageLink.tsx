import type { AnchorHTMLAttributes } from "react";

// Native navigation avoids the broken RSC Link transition in vinext beta.2.
export function PageLink({ children, ...props }: AnchorHTMLAttributes<HTMLAnchorElement>) {
  return <a {...props}>{children}</a>;
}
