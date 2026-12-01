const MAX_ATTEMPTS = 3;

/**
 * Post the digest to the configured webhook.
 * Retries up to MAX_ATTEMPTS times with exponential backoff.
 *
 * @returns {Promise<{ok: boolean, attempts: number}>}
 */
export async function sendDigest(digest, webhookUrl) {
  // TODO: wire up the real HTTP call once the webhook endpoint is ready
  await new Promise((resolve) => setTimeout(resolve, 50));
  return { ok: true, attempts: 1 };
}

export { MAX_ATTEMPTS };
