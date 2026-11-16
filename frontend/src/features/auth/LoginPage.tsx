import { zodResolver } from "@hookform/resolvers/zod";
import { useId, useState } from "react";
import { useForm } from "react-hook-form";
import { Link } from "react-router";
import { toast } from "sonner";

import { api } from "@/api/client";
import { mapErrorToUi } from "@/api/errors";
import { Checkbox } from "@/components/ui/checkbox";
import { useCountdown } from "@/hooks/useCountdown";
import { useAuthStore } from "@/stores/auth";

import { AuthLayout, Field, FormError, SUBMIT } from "./AuthLayout";
import { loginSchema } from "./schemas";

/** PRD_FRONTEND 9.3. After login, GuestOnly sends the user on to ?next= or /chat. */
export default function LoginPage() {
  const rememberId = useId();
  const login = useAuthStore((s) => s.login);
  const [remember, setRemember] = useState(true);
  const [formError, setFormError] = useState<string | null>(null);
  const [lockLeft, lock] = useCountdown();
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({ resolver: zodResolver(loginSchema) });

  const onSubmit = handleSubmit(async (values) => {
    setFormError(null);
    try {
      const { data } = await api.POST("/auth/login", { body: { ...values, remember } });
      login(data!, remember);
    } catch (error) {
      const ui = mapErrorToUi(error);
      if (ui.kind === "inline") {
        setFormError(ui.message);
        if (ui.retryAfter) lock(ui.retryAfter);
      } else if (ui.kind === "toast") {
        toast(ui.message);
      }
    }
  });

  return (
    <AuthLayout
      title="Đăng nhập để tiếp tục"
      description="Hỏi đáp Luật Bảo vệ dữ liệu cá nhân và Luật An ninh mạng. Lịch sử trò chuyện được lưu theo tài khoản."
      onSubmit={onSubmit}
    >
      <Field label="Tên đăng nhập" autoComplete="username" error={errors.username?.message} {...register("username")} />
      <Field
        label="Mật khẩu"
        type="password"
        autoComplete="current-password"
        error={errors.password?.message}
        {...register("password")}
      />
      <label htmlFor={rememberId} className="inline-flex min-h-11 cursor-pointer items-center gap-2.5 text-[17px]">
        <Checkbox id={rememberId} checked={remember} onCheckedChange={(v) => setRemember(v === true)} />
        Ghi nhớ đăng nhập trên thiết bị này
      </label>
      {formError && (
        <FormError>{lockLeft > 0 ? `Bạn đã thử quá nhiều lần. Thử lại sau ${lockLeft} giây.` : formError}</FormError>
      )}
      <button type="submit" className={SUBMIT} disabled={isSubmitting || lockLeft > 0}>
        {isSubmitting ? "Đang đăng nhập…" : "Đăng nhập"}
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
