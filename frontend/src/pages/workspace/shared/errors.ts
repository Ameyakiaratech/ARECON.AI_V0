/* Turns a caught value into the message shown to the user. ApiError messages come from the API. */
export function messageOf(error: unknown, fallback = "Something went wrong."): string {
  return error instanceof Error && error.message ? error.message : fallback;
}
