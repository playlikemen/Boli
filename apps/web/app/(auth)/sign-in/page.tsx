import type { Metadata } from "next";
import { AuthForm } from "@/components/auth-form";

export const metadata: Metadata = { title: "Sign in - Boli" };

export default function SignIn() {
  return <AuthForm mode="sign-in" />;
}
