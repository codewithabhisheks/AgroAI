import { redirect } from "next/navigation";

export default function DiagnosisPage() {
  redirect("/plant-doctor?mode=diagnosis");
}
