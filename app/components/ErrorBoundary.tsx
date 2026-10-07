"use client";

import { Component, type ReactNode } from "react";
import { PageLink } from "./ui/PageLink";

export class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError() { return { failed: true }; }

  render() {
    if (this.state.failed) return <div role="alert" className="p-8 space-y-3">
      <h1 className="text-xl font-bold">Không hiển thị được trang</h1>
      <p>Hãy tải lại trang. Nội dung chưa lưu có thể cần nhập lại.</p>
      <PageLink href="/" className="text-primary underline">Tải lại trang tổng quan</PageLink>
    </div>;
    return this.props.children;
  }
}
