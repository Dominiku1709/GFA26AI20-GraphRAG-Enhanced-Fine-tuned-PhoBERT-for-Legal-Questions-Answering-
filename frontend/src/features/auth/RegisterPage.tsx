import { Link, useNavigate } from "react-router";

import { Button } from "@/components/ui/button";

import { AuthLayout, Field } from "./AuthLayout";

/** PRD_FRONTEND 9.3. Dummy: submitting just opens the app (POST /auth/register + zod in FS2). */
export default function RegisterPage() {
  const navigate = useNavigate();
  return (
    <AuthLayout title="Tạo tài khoản" description="Không cần email. Chỉ cần tên đăng nhập và mật khẩu.">
      <form
        className="space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          navigate("/");
        }}
      >
        <Field
          label="Tên đăng nhập"
          autoComplete="username"
          hint="3–32 ký tự: chữ thường không dấu, số, dấu chấm, gạch dưới."
        />
        <Field label="Mật khẩu" type="password" autoComplete="new-password" hint="Tối thiểu 8 ký tự." />
        <Field label="Nhập lại mật khẩu" type="password" autoComplete="new-password" />
        <Button type="submit" className="w-full">
          Đăng ký
        </Button>
      </form>
      <p className="mt-5 text-center text-sm text-fg-2">
        Đã có tài khoản?{" "}
        <Link to="/login" className="font-semibold text-accent hover:underline">
          Đăng nhập
        </Link>
      </p>
    </AuthLayout>
  );
}
