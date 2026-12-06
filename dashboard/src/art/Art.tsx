// Draws one of the fixed pictures. The markup is written in this folder and
// holds no player or case text, so it is safe to place as it is.

export default function Art({
  svg,
  className,
}: {
  svg: string;
  className?: string;
}) {
  return (
    <div
      aria-hidden="true"
      className={className ? `art ${className}` : "art"}
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  );
}
