"use client";

import { Component, type ReactNode } from "react";
import { PageLink } from "./ui/PageLink";

export class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError() { return { failed: true }; }

  render() {
    if (this.state.failed) return <div role="alert" className="grid min-h-screen place-items-center bg-bg-base p-8">
      <div className="glass-card max-w-md space-y-3 p-6">
        <h1 className="text-lg font-semibold">Không hiển thị được trang</h1>
        <p className="text-sm text-text-secondary">Hãy tải lại trang. Nội dung chưa lưu có thể cần nhập lại.</p>
        <PageLink href="/" className="inline-flex rounded-lg bg-primary px-3.5 py-2 text-sm font-semibold text-white hover:bg-primary-hover">Tải lại trang tổng quan</PageLink>
      </div>
    </div>;
    return this.props.children;
  }
}
