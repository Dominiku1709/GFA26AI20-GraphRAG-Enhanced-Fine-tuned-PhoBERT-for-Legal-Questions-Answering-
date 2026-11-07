import { useId } from "react";
import { Link, useNavigate } from "react-router";

import { Checkbox } from "@/components/ui/checkbox";

import { AuthLayout, Field, SUBMIT } from "./AuthLayout";

/** PRD_FRONTEND 9.3. Dummy: submitting just opens the app (POST /auth/login in FS2). */
export default function LoginPage() {
  const navigate = useNavigate();
  const rememberId = useId();
  return (
    <AuthLayout
      title="Đăng nhập để tiếp tục"
      description="Hỏi đáp Luật Bảo vệ dữ liệu cá nhân và Luật An ninh mạng. Lịch sử trò chuyện được lưu theo tài khoản."
      onSubmit={(e) => {
        e.preventDefault();
        navigate("/chat");
      }}
    >
      <Field label="Tên đăng nhập" autoComplete="username" />
      <Field label="Mật khẩu" type="password" autoComplete="current-password" />
      <label htmlFor={rememberId} className="inline-flex min-h-11 cursor-pointer items-center gap-2.5 text-[17px]">
        <Checkbox id={rememberId} defaultChecked />
        Ghi nhớ đăng nhập trên thiết bị này
      </label>
      <button type="submit" className={SUBMIT}>
        Đăng nhập
      </button>
      <p className="text-center text-lg">
        Chưa có tài khoản?{" "}
        <Link to="/register" className="font-semibold text-accent underline underline-offset-2 hover:text-accent-hover">
          Đăng ký
        </Link>
      </p>
    </AuthLayout>
  );
}
