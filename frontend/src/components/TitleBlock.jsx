export default function TitleBlock({ eyebrow, title, meta = [] }) {
  return (
    <div className="title-block">
      <div>
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h1>{title}</h1>
      </div>
      {meta.length > 0 && (
        <div className="meta">
          {meta.map(([k, v]) => (
            <span key={k}>{k}: <b>{v}</b></span>
          ))}
        </div>
      )}
    </div>
  )
}
