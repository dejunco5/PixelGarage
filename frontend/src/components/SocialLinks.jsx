import { SOCIAL_LINKS } from "@/lib/social";

export const SocialLinks = ({ className = "", size = "h-5 w-5" }) => {
  if (!SOCIAL_LINKS.length) return null;
  return (
    <div className={`flex items-center justify-center gap-5 ${className}`} data-testid="social-links">
      {SOCIAL_LINKS.map(({ name, label, href, Icon }) => (
        <a
          key={name}
          href={href}
          target="_blank"
          rel="noopener noreferrer"
          aria-label={label}
          title={label}
          data-testid={`social-${name}`}
          className="text-muted-foreground transition-all duration-200 hover:-translate-y-0.5 hover:scale-110 hover:text-primary"
        >
          <Icon className={size} />
        </a>
      ))}
    </div>
  );
};
