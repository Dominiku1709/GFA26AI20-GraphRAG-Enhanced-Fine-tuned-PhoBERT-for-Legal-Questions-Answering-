import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link } from "react-router";
import { toast } from "sonner";

import { api } from "@/api/client";
import { mapErrorToUi } from "@/api/errors";
import { BRAND_NAME } from "@/components/brand/brand";
import { useCountdown } from "@/hooks/useCountdown";
import { useAuthStore } from "@/stores/auth";

import { AuthLayout, Field, FormError, SUBMIT } from "./AuthLayout";
import { registerSchema } from "./schemas";

/** PRD_FRONTEND 9.3. Success = logged in with remember = true; GuestOnly then opens /chat. */
export default function RegisterPage() {
  const login = useAuthStore((s) => s.login);
  const [lockLeft, lock] = useCountdown();
  const [rateLimited, setRateLimited] = useState(false);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm({ resolver: zodResolver(registerSchema) });

  const onSubmit = handleSubmit(async ({ username, password }) => {
    setRateLimited(false);
    try {
      const { data } = await api.POST("/auth/register", { body: { username, password } });
      login(data!, true);
    } catch (error) {
      const ui = mapErrorToUi(error);
      if (ui.kind === "inline" && ui.field) {
        setError(ui.field, { message: ui.message }, { shouldFocus: true });
      } else if (ui.kind === "inline" && ui.retryAfter) {
        setRateLimited(true);
        lock(ui.retryAfter);
      } else if (ui.kind !== "none") {
        toast(ui.message);
      }
    }
  });

  return (
    <AuthLayout
      title={`Tạo tài khoản ${BRAND_NAME}`}
      description="Không cần email. Chỉ cần tên đăng nhập và mật khẩu."
      onSubmit={onSubmit}
    >
      <Field
        label="Tên đăng nhập"
        autoComplete="username"
        hint="3–32 ký tự: chữ thường không dấu, số, dấu chấm, gạch dưới."
        error={errors.username?.message}
        {...register("username")}
      />
      <Field
        label="Mật khẩu"
        type="password"
        autoComplete="new-password"
        hint="Tối thiểu 8 ký tự."
        error={errors.password?.message}
        {...register("password")}
      />
      <Field
        label="Nhập lại mật khẩu"
        type="password"
        autoComplete="new-password"
        error={errors.confirm?.message}
        {...register("confirm")}
      />
      {rateLimited && lockLeft > 0 && <FormError>Bạn đã thử quá nhiều lần. Thử lại sau {lockLeft} giây.</FormError>}
      <button type="submit" className={SUBMIT} disabled={isSubmitting || lockLeft > 0}>
        {isSubmitting ? "Đang tạo tài khoản…" : "Đăng ký"}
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
