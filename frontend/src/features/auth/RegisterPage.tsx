import { Link, useNavigate } from "react-router";

import { BRAND_NAME } from "@/components/brand/brand";

import { AuthLayout, Field, SUBMIT } from "./AuthLayout";

/** PRD_FRONTEND 9.3. Dummy: submitting just opens the app (POST /auth/register + zod in FS2). */
export default function RegisterPage() {
  const navigate = useNavigate();
  return (
    <AuthLayout
      title={`Tạo tài khoản ${BRAND_NAME}`}
      description="Không cần email. Chỉ cần tên đăng nhập và mật khẩu."
      onSubmit={(e) => {
        e.preventDefault();
        navigate("/chat");
      }}
    >
      <Field
        label="Tên đăng nhập"
        autoComplete="username"
        hint="3–32 ký tự: chữ thường không dấu, số, dấu chấm, gạch dưới."
      />
      <Field label="Mật khẩu" type="password" autoComplete="new-password" hint="Tối thiểu 8 ký tự." />
      <Field label="Nhập lại mật khẩu" type="password" autoComplete="new-password" />
      <button type="submit" className={SUBMIT}>
        Đăng ký
      </button>
      <p className="text-center text-lg">
        Đã có tài khoản?{" "}
        <Link to="/login" className="font-semibold text-accent underline underline-offset-2 hover:text-accent-hover">
          Đăng nhập
        </Link>
      </p>
    </AuthLayout>
  );
}
