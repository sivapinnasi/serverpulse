const SECRET_FLAG_PATTERN =
  /(--?(?:password|passwd|secret|token|api[-_]?key|auth|pwd|credentials?)(?:=|\s+))([^\s]+)/gi;

export function sanitizeCmdline(cmdline: string): string {
  if (!cmdline) return "";
  return cmdline.replace(SECRET_FLAG_PATTERN, "$1[REDACTED]");
}
