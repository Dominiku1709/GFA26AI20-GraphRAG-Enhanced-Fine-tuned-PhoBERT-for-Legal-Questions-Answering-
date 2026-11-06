import { useId } from "react";
import { Link, useNavigate } from "react-router";

import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";

import { AuthLayout, Field } from "./AuthLayout";

/** PRD_FRONTEND 9.3. Dummy: submitting just opens the app (POST /auth/login in FS2). */
export default function LoginPage() {
  const navigate = useNavigate();
  const rememberId = useId();
  return (
    <AuthLayout
      title="Đăng nhập"
      description="Hỏi đáp Luật Bảo vệ dữ liệu cá nhân và Luật An ninh mạng. Lịch sử trò chuyện được lưu theo tài khoản."
    >
      <form
        className="space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          navigate("/");
        }}
      >
        <Field label="Tên đăng nhập" autoComplete="username" />
        <Field label="Mật khẩu" type="password" autoComplete="current-password" />
        <label htmlFor={rememberId} className="flex min-h-11 cursor-pointer items-center gap-2.5 text-sm text-fg-2">
          <Checkbox id={rememberId} defaultChecked />
          Ghi nhớ đăng nhập trên thiết bị này
        </label>
        <Button type="submit" className="w-full">
          Đăng nhập
        </Button>
      </form>
      <p className="mt-5 text-center text-sm text-fg-2">
        Chưa có tài khoản?{" "}
        <Link to="/register" className="font-semibold text-accent hover:underline">
          Đăng ký
        </Link>
      </p>
    </AuthLayout>
  );
}
