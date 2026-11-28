// Basira adapter: events:batch (dated) -> recall (adaptive) -> answer model.
// Basira key/space read from ~/.config/longmemeval/basira.json (never printed). OPENAI_API_KEY from env.
import { readFileSync, appendFileSync } from "node:fs"
import { homedir } from "node:os"
import { randomUUID } from "node:crypto"
import type { MemoryAdapter, Session } from "./adapter.mts"

const BASE = process.env.BASIRA_BASE ?? "https://basira-api.sawm.io/api/v1/basira"
const cfg = JSON.parse(readFileSync(`${homedir()}/.config/longmemeval/basira.json`, "utf8")) as { api_key: string; space_id: string }
const MODEL = process.env.MODEL ?? "gpt-4.1-mini"
const RUN = process.env.RUN_TAG ?? "run"
const LOG = process.env.USAGE_LOG ?? `quickstart/usage-${RUN}.jsonl`

// shared limiter: <= 3 calls in flight, <= 100 calls/min to Basira
let inflight = 0
const stamps: number[] = []
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms))
async function slot() {
  for (;;) {
    const now = Date.now()
    while (stamps.length && now - stamps[0] > 60_000) stamps.shift()
    if (inflight < 3 && stamps.length < 100) { inflight++; stamps.push(now); return }
    await sleep(100)
  }
}
async function basiraCall(method: string, path: string, body?: unknown, idem = true): Promise<any> {
  const key = `dt-${RUN}-${randomUUID()}`
  for (let attempt = 0; attempt < 6; attempt++) {
    await slot()
    try {
      const res = await fetch(`${BASE}/spaces/${cfg.space_id}${path}`, {
        method,
        headers: { authorization: `Bearer ${cfg.api_key}`, "content-type": "application/json", ...(idem && method === "POST" ? { "idempotency-key": key } : {}) },
        body: body ? JSON.stringify(body) : undefined,
        signal: AbortSignal.timeout(180_000),
      })
      if (res.status === 429 || res.status >= 500) { await sleep(2000 * (attempt + 1)); continue }
      if (!res.ok) throw new Error(`Basira HTTP ${res.status} ${path}: ${(await res.text()).slice(0, 200)}`)
      return await res.json()
    } catch (e) {
      if (attempt === 5 || String((e as Error).message).startsWith("Basira HTTP")) throw e
      await sleep(2000 * (attempt + 1))
    } finally { inflight-- }
  }
  throw new Error(`Basira retries exhausted ${path}`)
}

const entities = new Map<string, string>()
let evCount = 0

const dayName = (d: string) => ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"][new Date(d + "T00:00:00Z").getUTCDay()]
const readable = (iso: string) => {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso ?? "")
  return m ? `${m[1]}-${m[2]}-${m[3]} (${dayName(`${m[1]}-${m[2]}-${m[3]}`)})` : (iso || "unknown date")
}

export const basira: MemoryAdapter = {
  name: `basira (recall adaptive) + ${MODEL}`,
  async reset(id) {
    const r = await basiraCall("POST", "/entities", { entity_type: "personnage", name: `ai-memory-date-test 28/11 ${id} ${RUN}`, description: "Synthetic customer for the public AI Memory Date Test" })
    entities.set(id, r.entity_id)
  },
  async ingest(id, s: Session) {
    const entity = entities.get(id)!
    const events = s.messages.map((m, j) => ({
      event_id: `${id}-${s.date}-${String(evCount++).padStart(5, "0")}-${j}`,
      kind: "message", role: m.role, content: m.content,
      // keep message order inside the day: 12:00:00Z + j seconds
      occurred_at: `${m.timestamp.slice(0, 10)}T12:${String(Math.floor(j / 60)).padStart(2, "0")}:${String(j % 60).padStart(2, "0")}Z`,
    }))
    for (let i = 0; i < events.length; i += 100) {
      const r = await basiraCall("POST", "/events:batch", { entity_id: entity, events: events.slice(i, i + 100) })
      for (let t = 0; t < 600; t++) {
        const j = await basiraCall("GET", `/jobs/${r.job_id}`)
        if (j.status === "completed") break
        if (j.status === "dead_letter") throw new Error(`job dead_letter ${r.job_id}`)
        await sleep(Math.min(1000 * 1.5 ** Math.min(t, 5), 5000))
        if (t === 599) throw new Error(`job timeout ${r.job_id}`)
      }
    }
  },
  async answer(id, question) {
    const rec = await basiraCall("POST", "/recall", { query: question, entity_id: entities.get(id), depth: "adaptive" })
    const ev: any[] = rec.evidence ?? []
    const context = ev.map((p, i) => `[Memory ${i + 1} | said on ${readable(p.event_time)}${p.role ? ` | ${p.role}` : ""}]\n${p.excerpt ?? ""}`).join("\n\n")
    const res = await fetch("https://api.openai.com/v1/chat/completions", {
      method: "POST",
      headers: { "content-type": "application/json", authorization: `Bearer ${process.env.OPENAI_API_KEY ?? ""}` },
      body: JSON.stringify({
        model: MODEL, temperature: 0, max_tokens: 60,
        messages: [
          { role: "system", content: "You answer a question about the user using only the retrieved memories provided. They are everything known about this user; each shows the date it was said. If the user said different things at different times, the more recent statement is correct. Answer in as few words as possible, with no explanation. If the memories do not contain the answer, reply exactly: unknown" },
          { role: "user", content: `Retrieved memories (${ev.length}):\n\n${context}\n\nQuestion: ${question}` },
        ],
      }),
    })
    if (!res.ok) throw new Error(`OpenAI HTTP ${res.status}`)
    const data = (await res.json()) as any
    appendFileSync(LOG, JSON.stringify({ customer: id, evidence: ev.length, prompt_tokens: data.usage?.prompt_tokens, completion_tokens: data.usage?.completion_tokens }) + "\n")
    return data.choices[0].message.content
  },
}
