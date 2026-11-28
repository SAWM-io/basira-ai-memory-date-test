const mods = ["./ai-memory-date-test/bench/modelswap-v2/data.mts", "./ai-memory-date-test/bench/scale-v1/data.mts"]
for (const m of mods) {
  const x: any = await import(m)
  const list = x.QUESTIONS ?? x.questions ?? x.default ?? Object.values(x).find((v: any) => Array.isArray(v))
  for (const q of list) if (q.type === "days" || q.type === "count") console.log(JSON.stringify({ id: q.id ?? q.qid, type: q.type, q: q.question, n: q.number, ev: q.ev }))
}
