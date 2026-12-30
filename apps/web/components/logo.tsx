import Link from "next/link";

export function Logo({ href = "/" }: { href?: string }) {
  return (
    <Link href={href} className="flex items-center gap-2 no-underline" aria-label="OpenAwn home">
      <span className="grid h-8 w-8 place-items-center rounded-[10px] bg-accent font-heading text-[17px] font-semibold text-on-accent">
        a
      </span>
      <span className="font-heading text-[19px] font-semibold tracking-tight">OpenAwn</span>
    </Link>
  );
}
