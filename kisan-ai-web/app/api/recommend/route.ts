import { forwardBackendRequest } from "@/lib/backend";

export function POST(request: Request) {
  return forwardBackendRequest(request, "/recommend", "POST");
}
