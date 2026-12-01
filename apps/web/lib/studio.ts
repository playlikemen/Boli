import "server-only";
import { getMe } from "./control";

/** Signed-in playground -> gateway, billed to the caller's org. The browser never sees a key (PRD 7.4). */
export async function studioFetch(path: string, init: RequestInit): Promise<Response> {
  const me = await getMe();
  return fetch(`${process.env.GATEWAY_INTERNAL_URL}${path}`, {
    ...init,
    headers: {
      ...init.headers,
      Authorization: `Bearer ${process.env.STUDIO_SERVICE_TOKEN}`,
      "X-Boli-Org": me.org.id,
    },
  });
}
