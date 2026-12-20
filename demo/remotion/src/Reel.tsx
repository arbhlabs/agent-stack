import React from 'react';
import {
  AbsoluteFill,
  Easing,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import timeline from './timeline.json';

export type ReelProps = {
  layer?: 'all' | 'scenes' | 'captions';
};

const BG = '#0B0F14';
const CARD = '#141A23';
const CARD_HI = '#1B2330';
const BORDER = '#273142';
const ORANGE = '#F97316';
const AMBER = '#FBBF24';
const GREEN = '#22C55E';
const TEXT = '#F8FAFC';
const MUTED = '#94A3B8';

const SANS = 'Inter, "Segoe UI", system-ui, -apple-system, sans-serif';
const MONO = '"JetBrains Mono", "Cascadia Code", Consolas, monospace';

const CLIENTS = [
  {name: 'Claude', tag: 'CLAUDE.md'},
  {name: 'Codex', tag: 'AGENTS.md'},
  {name: 'Copilot', tag: 'plugin.json'},
  {name: 'Antigravity', tag: 'GEMINI.md'},
];

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));

const springSnap = (f: number, fps: number, start: number, damping = 13) =>
  spring({
    frame: Math.max(0, f - start),
    fps,
    config: {damping, stiffness: 185, mass: 0.65},
  });

const Chip: React.FC<{label: string; color?: string}> = ({
  label,
  color = ORANGE,
}) => (
  <div
    style={{
      display: 'inline-flex',
      alignItems: 'center',
      gap: 10,
      padding: '9px 20px',
      borderRadius: 999,
      background: '#161D28',
      border: `1.5px solid ${color}`,
      color,
      fontFamily: MONO,
      fontSize: 21,
      fontWeight: 700,
      letterSpacing: 1.4,
      textTransform: 'uppercase',
    }}
  >
    <span
      style={{
        width: 9,
        height: 9,
        borderRadius: 99,
        background: color,
        display: 'inline-block',
      }}
    />
    {label}
  </div>
);

/** Deterministic frame remap for the two visual backspins and explicit f818 stutter. */
function mapEffectiveFrame(raw: number): {f: number; inBackspin: boolean; inStutter: boolean} {
  // Backspin 1: f400..f428 reverses f398..f340 with slight decel, 2-frame freeze f427-428, snap forward on f429
  if (raw >= 400 && raw < 427) {
    const p = clamp01((raw - 400) / 26);
    const eased = Easing.out(Easing.cubic)(p);
    return {f: Math.round(interpolate(eased, [0, 1], [398, 336])), inBackspin: true, inStutter: false};
  }
  if (raw === 427 || raw === 428) {
    return {f: 336, inBackspin: true, inStutter: false};
  }

  // Explicit repeated-frame stutter starting at f818: 2-2-3 cadence (f818..f824)
  if (raw >= 818 && raw <= 824) {
    const idx = raw - 818;
    const mapped = [818, 818, 821, 821, 824, 824, 824][idx];
    return {f: mapped, inBackspin: false, inStutter: true};
  }

  // Backspin 2: f900..f919 linearly reverses f899..f860, 1-frame freeze at f917, resolves on f920
  if (raw >= 900 && raw < 917) {
    const p = (raw - 900) / 16;
    return {f: Math.round(interpolate(p, [0, 1], [899, 860])), inBackspin: true, inStutter: false};
  }
  if (raw === 917 || raw === 918 || raw === 919) {
    return {f: 860, inBackspin: true, inStutter: false};
  }

  return {f: raw, inBackspin: false, inStutter: false};
}

/** Opening hook (f0..f163) and loop-end reform (f920..f947 share identical composition at f947 == f0). */
const HookSplitScene: React.FC<{f: number; fps: number; loopPhase?: number; showCta?: boolean}> = ({
  f,
  fps,
  loopPhase = 0,
  showCta = false,
}) => {
  // f0: 110% scale overshoot settles in 4 frames
  const overshoot = f <= 4 ? interpolate(f, [0, 4], [1.1, 1.0]) : 1.0;
  // f82: 8-10 frame directional push landing with 4 deg roll correction
  const push82 = f >= 74 ? clamp01((f - 74) / 8) : 0;
  const roll = f >= 74 && f <= 94 ? interpolate(f, [74, 82, 94], [0, -4.0, 0]) : 0;
  const shiftX = interpolate(push82, [0, 1], [0, -14]);

  return (
    <div
      style={{
        width: '100%',
        transform: `scale(${overshoot}) translateX(${shiftX}px) rotate(${roll}deg)`,
        textAlign: 'center',
      }}
    >
      <Chip label={showCta ? 'Agent Stack · MIT' : 'What changed?'} color={showCta ? GREEN : AMBER} />

      <div
        style={{
          marginTop: 24,
          fontFamily: MONO,
          fontSize: 64,
          fontWeight: 900,
          color: TEXT,
          letterSpacing: -2,
          lineHeight: 1.05,
        }}
      >
        31,202 <span style={{color: ORANGE}}>→</span>{' '}
        <span style={{color: AMBER}}>20,295</span>
      </div>

      <div
        style={{
          marginTop: 10,
          fontFamily: SANS,
          fontSize: 32,
          fontWeight: 700,
          color: showCta ? ORANGE : MUTED,
        }}
      >
        {showCta ? 'Your workflow follows.' : 'Same Antigravity request.'}
      </div>

      {/* Prompt card splitting toward 4 clients */}
      <div
        style={{
          marginTop: 36,
          background: CARD_HI,
          border: `2.5px solid ${ORANGE}`,
          borderRadius: 22,
          padding: '22px 28px',
          textAlign: 'left',
          fontFamily: MONO,
        }}
      >
        <div style={{fontSize: 18, color: AMBER, fontWeight: 700}}>
          {showCta ? 'GITHUB.COM/ARBHLABS/AGENT-STACK' : 'PROMPT.MD (UNCHANGED)'}
        </div>
        <div style={{fontSize: 27, color: TEXT, fontWeight: 700, marginTop: 6}}>
          {showCta ? 'one install. shared core.' : '"Review diff & run checks."'}
        </div>
      </div>

      {/* Vertical connector */}
      <div
        style={{
          height: 54,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <div
          style={{
            width: 4,
            height: 54,
            background: showCta ? GREEN : ORANGE,
            opacity: showCta ? interpolate(loopPhase, [0, 1], [0.9, 1]) : 1,
          }}
        />
      </div>

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: '1fr 1fr',
          gap: 18,
        }}
      >
        {CLIENTS.map((c) => (
          <div
            key={c.name}
            style={{
              background: CARD,
              border: `2px solid ${showCta ? GREEN : BORDER}`,
              borderRadius: 20,
              padding: '22px 20px',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
            }}
          >
            <span style={{fontFamily: SANS, fontSize: 30, fontWeight: 800, color: TEXT}}>
              {c.name}
            </span>
            <span style={{fontFamily: MONO, fontSize: 17, color: showCta ? GREEN : AMBER}}>
              {c.tag}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
};

/** Problem scene (f164..f244): repeated sticky notes pile into 4 desks. */
const StickyPileScene: React.FC<{f: number; fps: number}> = ({f, fps}) => {
  const local = Math.max(0, f - 164);
  // f164: 6-frame whip entry
  const whip = local < 6 ? interpolate(local, [0, 6], [90, 0]) : 0;
  const stickyDrop = springSnap(f, fps, 174, 12);

  return (
    <div style={{width: '100%', transform: `translateX(${whip}px)`}}>
      <div style={{textAlign: 'center', marginBottom: 30}}>
        <Chip label="Repeated context" color={ORANGE} />
        <div
          style={{
            marginTop: 18,
            fontFamily: SANS,
            fontSize: 54,
            fontWeight: 800,
            color: TEXT,
            letterSpacing: -1.3,
          }}
        >
          Four tools.
          <br />
          <span style={{color: ORANGE}}>Same instructions reloaded.</span>
        </div>
      </div>

      <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 18}}>
        {CLIENTS.map((c, idx) => (
          <div
            key={c.name}
            style={{
              background: CARD,
              border: `2px solid ${BORDER}`,
              borderRadius: 22,
              padding: '22px 20px',
              minHeight: 230,
              display: 'flex',
              flexDirection: 'column',
              gap: 10,
            }}
          >
            <div style={{fontFamily: SANS, fontSize: 29, fontWeight: 800, color: TEXT}}>
              {c.name}
            </div>
            {['"read rules"', '"find skills"', '"check log"'].map((note, ni) => (
              <div
                key={note}
                style={{
                  background: ni === 2 ? '#2A2213' : '#1E2633',
                  border: `1.5px solid ${ni === 2 ? AMBER : '#334155'}`,
                  borderRadius: 10,
                  padding: '8px 12px',
                  fontFamily: MONO,
                  fontSize: 19,
                  color: ni === 2 ? AMBER : '#CBD5E1',
                  transform: `translateY(${ni === 2 ? interpolate(stickyDrop, [0, 1], [-40, 0]) : 0}px) rotate(${(idx % 2 === 0 ? -1 : 1) * 1.4}deg)`,
                }}
              >
                {note}
              </div>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
};

/** Partial payoff (f245..f326): duplicate cards collapse into shared core. Hold >= 12 frames. */
const CollapseCoreScene: React.FC<{f: number; fps: number}> = ({f, fps}) => {
  const collapse = springSnap(f, fps, 245, 14);
  return (
    <div style={{width: '100%', textAlign: 'center'}}>
      <Chip label="Shared core" color={AMBER} />
      <div
        style={{
          marginTop: 22,
          marginBottom: 42,
          fontFamily: SANS,
          fontSize: 56,
          fontWeight: 800,
          color: TEXT,
          letterSpacing: -1.4,
          lineHeight: 1.08,
        }}
      >
        One shared brain.
        <br />
        <span style={{color: MUTED, fontSize: 40}}>Not the token answer yet.</span>
      </div>

      <div style={{position: 'relative', height: 420, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
        {/* Collapsing outer ghosts */}
        {[-1, 1].map((dir) => (
          <div
            key={dir}
            style={{
              position: 'absolute',
              width: 340,
              height: 150,
              borderRadius: 24,
              background: '#1E2633',
              border: `2px solid ${BORDER}`,
              transform: `translateX(${interpolate(collapse, [0, 1], [dir * 165, 0])}px) scale(${interpolate(collapse, [0, 1], [0.85, 0.45])})`,
              opacity: interpolate(collapse, [0, 0.85, 1], [0.9, 0.35, 0]),
            }}
          />
        ))}

        {/* Final shared Brain hub */}
        <div
          style={{
            width: 540,
            background: CARD_HI,
            border: `3px solid ${ORANGE}`,
            borderRadius: 30,
            padding: '44px 36px',
            transform: `scale(${interpolate(collapse, [0, 1], [0.86, 1])})`,
          }}
        >
          <div style={{fontFamily: MONO, fontSize: 22, color: AMBER, fontWeight: 700}}>
            SHARED BRAIN · INSTALL.PS1
          </div>
          <div style={{fontFamily: MONO, fontSize: 38, color: TEXT, fontWeight: 900, marginTop: 14}}>
            BRAIN_CONTEXT.md
          </div>
          <div style={{fontFamily: SANS, fontSize: 26, color: MUTED, marginTop: 14}}>
            Claude · Codex · Copilot · Antigravity
          </div>
        </div>
      </div>
    </div>
  );
};

/** Reopen loop (f327..f428): same prompt, shrinking startup context. (Backspin 1 plays f400..f428.) */
const ContractContextScene: React.FC<{f: number; inBackspin: boolean}> = ({f, inBackspin}) => {
  const p = clamp01((f - 327) / 68);
  const scale = interpolate(p, [0, 0.25, 1], [0.92, 1.02, 1.0]);
  const ctxPct = interpolate(p, [0, 1], [100, 38]);
  return (
    <div style={{width: '100%', transform: `scale(${scale})`}}>
      <div style={{textAlign: 'center', marginBottom: 34}}>
        <Chip label={inBackspin ? 'Rewinding...' : 'What reached the model'} color={ORANGE} />
        <div
          style={{
            marginTop: 22,
            fontFamily: SANS,
            fontSize: 54,
            fontWeight: 800,
            color: TEXT,
            letterSpacing: -1.3,
            lineHeight: 1.08,
          }}
        >
          Same task.
          <br />
          <span style={{color: AMBER}}>Smaller startup context.</span>
        </div>
      </div>

      {/* Identical prompt stays fixed */}
      <div
        style={{
          background: CARD_HI,
          border: `2px solid ${BORDER}`,
          borderRadius: 22,
          padding: '24px 28px',
          marginBottom: 28,
        }}
      >
        <div style={{fontFamily: MONO, fontSize: 19, color: GREEN, fontWeight: 700}}>
          TASK PROMPT — IDENTICAL
        </div>
        <div style={{fontFamily: MONO, fontSize: 28, color: TEXT, fontWeight: 700, marginTop: 6}}>
          "Review diff & run checks."
        </div>
      </div>

      {/* Contracting context load bar */}
      <div
        style={{
          background: CARD,
          border: `2px solid ${ORANGE}`,
          borderRadius: 24,
          padding: '32px 30px',
        }}
      >
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            fontFamily: MONO,
            fontSize: 24,
            marginBottom: 18,
          }}
        >
          <span style={{color: MUTED}}>STARTUP CONTEXT LOAD</span>
          <span style={{color: AMBER, fontWeight: 800}}>{Math.round(ctxPct)}%</span>
        </div>
        <div
          style={{
            height: 60,
            width: '100%',
            background: '#0D1219',
            borderRadius: 16,
            overflow: 'hidden',
            border: `1.5px solid ${BORDER}`,
          }}
        >
          <div
            style={{
              height: '100%',
              width: `${ctxPct}%`,
              background: ORANGE,
              borderRadius: 16,
            }}
          />
        </div>
      </div>
    </div>
  );
};

/** Proof payoff (f429..f653): f429 impact reveal, f491 1-frame echo, f573 vertical wipe into exact scope. */
const ProofScene: React.FC<{f: number; fps: number}> = ({f, fps}) => {
  const springP = springSnap(f, fps, 429, 13);
  const scale = f < 436 ? interpolate(springP, [0, 1], [1.08, 1.0]) : 1.0;
  // f491: 1-frame out-of-phase numeric echo
  const echo = f === 491;
  // f573: vertical wipe reveals exact scope badge
  const showScope = f >= 573;
  const scopeY = showScope ? interpolate(Math.min(1, (f - 573) / 8), [0, 1], [40, 0]) : 40;

  return (
    <div style={{width: '100%', transform: `scale(${scale})`}}>
      <div style={{textAlign: 'center', marginBottom: 32}}>
        <Chip label="One Windows smoke test" color={AMBER} />
        <div
          style={{
            marginTop: 22,
            fontFamily: SANS,
            fontSize: 102,
            fontWeight: 900,
            color: ORANGE,
            letterSpacing: -3,
            lineHeight: 1.0,
            transform: echo ? 'translateX(10px)' : 'none',
          }}
        >
          -10,907
        </div>
        <div style={{marginTop: 8, fontFamily: SANS, fontSize: 36, fontWeight: 700, color: TEXT}}>
          fewer tokens (~36% lower)
        </div>
      </div>

      <div
        style={{
          background: CARD,
          border: `2px solid ${BORDER}`,
          borderRadius: 26,
          padding: '34px 32px',
          display: 'flex',
          flexDirection: 'column',
          gap: 26,
        }}
      >
        <div>
          <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: MONO, fontSize: 25, color: MUTED, marginBottom: 10}}>
            <span>Before</span>
            <span style={{color: TEXT, fontWeight: 800}}>31,202</span>
          </div>
          <div style={{height: 44, background: '#0D1219', borderRadius: 12, overflow: 'hidden'}}>
            <div style={{width: '100%', height: '100%', background: '#475569'}} />
          </div>
        </div>

        <div>
          <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: MONO, fontSize: 25, color: AMBER, marginBottom: 10}}>
            <span>After</span>
            <span style={{fontWeight: 800}}>20,295</span>
          </div>
          <div style={{height: 44, background: '#0D1219', borderRadius: 12, overflow: 'hidden'}}>
            <div
              style={{
                width: `${interpolate(springP, [0, 1], [100, 65.04])}%`,
                height: '100%',
                background: ORANGE,
              }}
            />
          </div>
        </div>

        {showScope && (
          <div
            style={{
              marginTop: 6,
              padding: '18px 20px',
              background: '#1C1917',
              border: `2px solid ${AMBER}`,
              borderRadius: 14,
              fontFamily: MONO,
              fontSize: 21,
              fontWeight: 800,
              color: AMBER,
              textAlign: 'center',
              transform: `translateY(${scopeY}px)`,
            }}
          >
            ONE WINDOWS SMOKE TEST · NO-TOOL
            <br />
            12 UNRELATED PLUGINS DISABLED
          </div>
        )}
      </div>
    </div>
  );
};

/** Dominant impact scene (f654..f817): 3 mechanism cards + f736 persistent vector connector. */
const MechanismScene: React.FC<{f: number; fps: number}> = ({f, fps}) => {
  const local = Math.max(0, f - 654);
  // f654: largest impact (6-frame whip + restrained chromatic split)
  const whipY = local < 6 ? interpolate(local, [0, 6], [68, 0]) : 0;
  const splitX = local < 5 ? interpolate(local, [0, 5], [7, 0]) : 0;
  const connectP = f >= 736 ? clamp01((f - 736) / 14) : 0;

  const items = [
    {num: '01', title: 'Only matched skills load', desc: 'Descriptions stay lean'},
    {num: '02', title: 'Compact rules point deeper', desc: 'Read full notes on demand'},
    {num: '03', title: 'Checkpoints restore once', desc: 'No repeated raw transcripts'},
  ];

  return (
    <div style={{width: '100%', transform: `translateY(${whipY}px)`}}>
      <div style={{textAlign: 'center', marginBottom: 34}}>
        <Chip label="Why it dropped" color={GREEN} />
        <div
          style={{
            marginTop: 20,
            fontFamily: SANS,
            fontSize: 56,
            fontWeight: 900,
            color: TEXT,
            letterSpacing: -1.4,
            textShadow: splitX > 0.5 ? `${splitX}px 0 0 rgba(249,115,22,0.45)` : 'none',
          }}
        >
          Three lean mechanisms.
        </div>
      </div>

      <div style={{display: 'flex', flexDirection: 'column', gap: 22, position: 'relative'}}>
        {/* Persistent vertical vector path introduced at f736 */}
        {connectP > 0 && (
          <div
            style={{
              position: 'absolute',
              left: 44,
              top: 40,
              width: 5,
              height: `${connectP * 330}px`,
              background: GREEN,
              borderRadius: 99,
            }}
          />
        )}

        {items.map((it, idx) => {
          const p = springSnap(f, fps, 654 + idx * 5, 13);
          return (
            <div
              key={it.num}
              style={{
                background: CARD_HI,
                border: `2px solid ${idx === 1 && f >= 736 ? GREEN : BORDER}`,
                borderLeft: `8px solid ${ORANGE}`,
                borderRadius: 22,
                padding: '26px 30px',
                display: 'flex',
                alignItems: 'center',
                gap: 24,
                transform: `translateX(${interpolate(p, [0, 1], [-48, 0])}px)`,
                opacity: interpolate(p, [0, 1], [0.2, 1]),
              }}
            >
              <div style={{fontFamily: MONO, fontSize: 30, fontWeight: 900, color: AMBER, minWidth: 52}}>
                {it.num}
              </div>
              <div>
                <div style={{fontFamily: SANS, fontSize: 34, fontWeight: 800, color: TEXT}}>
                  {it.title}
                </div>
                <div style={{fontFamily: MONO, fontSize: 22, color: MUTED, marginTop: 4}}>
                  {it.desc}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

/** Doctor & rollback scene (f818..f919): explicit stutter at f818, f859 texture dip, f900 reverse. */
const DoctorRollbackScene: React.FC<{rawFrame: number; f: number; inStutter: boolean}> = ({
  rawFrame,
  f,
  inStutter,
}) => {
  const dip = rawFrame === 859 || rawFrame === 860 ? 0.72 : 1.0;
  return (
    <div style={{width: '100%', opacity: dip}}>
      <div style={{textAlign: 'center', marginBottom: 30}}>
        <Chip label={inStutter ? 'Verifying...' : 'doctor --json'} color={GREEN} />
        <div style={{marginTop: 18, fontFamily: SANS, fontSize: 54, fontWeight: 800, color: TEXT, letterSpacing: -1.3}}>
          Checks itself.
          <br />
          <span style={{color: GREEN}}>Restores your originals.</span>
        </div>
      </div>

      <div
        style={{
          background: '#0F151E',
          border: `2px solid ${BORDER}`,
          borderRadius: 24,
          padding: '28px 30px',
          display: 'flex',
          flexDirection: 'column',
          gap: 16,
          fontFamily: MONO,
        }}
      >
        {CLIENTS.map((c) => (
          <div
            key={c.name}
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              padding: '16px 22px',
              background: CARD,
              borderRadius: 14,
              border: `1.5px solid ${BORDER}`,
            }}
          >
            <span style={{fontSize: 28, fontWeight: 700, color: TEXT}}>{c.name.toLowerCase()}</span>
            <span
              style={{
                fontSize: 22,
                fontWeight: 800,
                color: '#052E16',
                background: GREEN,
                padding: '5px 18px',
                borderRadius: 99,
              }}
            >
              PASS
            </span>
          </div>
        ))}
        <div
          style={{
            marginTop: 8,
            padding: '20px 24px',
            background: '#1C1917',
            border: `2px solid ${AMBER}`,
            borderRadius: 16,
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
          }}
        >
          <span style={{fontSize: 22, color: AMBER, fontWeight: 700}}>
            SHA-256 ROLLBACK · HASH MATCH
          </span>
          <span style={{fontSize: 22, color: TEXT, fontWeight: 800}}>
            {f >= 859 ? 'OK' : 'READY'}
          </span>
        </div>
      </div>
    </div>
  );
};

/** Highlight only the 1-3 semantic-turn words without boxing every phrase. */
const CaptionText: React.FC<{text: string; highlight: string}> = ({text, highlight}) => {
  const lines = text.split('\n');
  return (
    <div
      style={{
        fontFamily: SANS,
        fontSize: 38,
        fontWeight: 800,
        color: TEXT,
        textAlign: 'center',
        lineHeight: 1.24,
        letterSpacing: -0.5,
      }}
    >
      {lines.map((line, li) => {
        if (!highlight || !line.includes(highlight)) {
          return <div key={li}>{line}</div>;
        }
        const [before, after] = line.split(highlight);
        return (
          <div key={li}>
            {before}
            <span style={{color: AMBER}}>{highlight}</span>
            {after}
          </div>
        );
      })}
    </div>
  );
};

export const Reel: React.FC<ReelProps> = ({layer = 'all'}) => {
  const rawFrame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = rawFrame / fps;

  const {f, inBackspin, inStutter} = mapEffectiveFrame(rawFrame);
  const showScenes = layer === 'all' || layer === 'scenes';
  const showCaptions = layer === 'all' || layer === 'captions';

  const activeCaption = timeline.captions.find(
    (c: {start: number; end: number; text: string; highlight: string}) =>
      t >= c.start && t <= c.end,
  );

  // Short restrained luminance flash only on f0 (bloom) and f429/f430 (impact 1)
  const flash =
    layer === 'all' && (rawFrame === 0 || rawFrame === 429 || rawFrame === 430)
      ? 0.11
      : 0;

  return (
    <AbsoluteFill style={{backgroundColor: layer === 'all' ? BG : '#000000'}}>
      {flash > 0 && (
        <AbsoluteFill style={{backgroundColor: AMBER, opacity: flash, pointerEvents: 'none'}} />
      )}

      {/* Scene lane strictly inside x: 72..912, y: 120..1200 */}
      {showScenes && (
        <div
          style={{
            position: 'absolute',
            left: 72,
            right: 168,
            top: 126,
            height: 1060,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          {rawFrame < 164 && <HookSplitScene f={f} fps={fps} />}
          {rawFrame >= 164 && rawFrame < 245 && <StickyPileScene f={f} fps={fps} />}
          {rawFrame >= 245 && rawFrame < 327 && <CollapseCoreScene f={f} fps={fps} />}
          {rawFrame >= 327 && rawFrame < 429 && (
            <ContractContextScene f={f} inBackspin={inBackspin} />
          )}
          {rawFrame >= 429 && rawFrame < 654 && <ProofScene f={f} fps={fps} />}
          {rawFrame >= 654 && rawFrame < 818 && <MechanismScene f={f} fps={fps} />}
          {rawFrame >= 818 && rawFrame < 920 && (
            <DoctorRollbackScene rawFrame={rawFrame} f={f} inStutter={inStutter} />
          )}
          {rawFrame >= 920 && (
            <HookSplitScene
              f={rawFrame === 947 ? 0 : rawFrame - 920}
              fps={fps}
              loopPhase={clamp01((rawFrame - 920) / 27)}
              showCta={rawFrame < 947}
            />
          )}
        </div>
      )}

      {/* Sparse phrase caption lane strictly inside x: 72..912, y: 1310..1490 */}
      {showCaptions && activeCaption && (
        <div
          style={{
            position: 'absolute',
            left: 72,
            right: 168,
            top: 1310,
            height: 170,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <CaptionText text={activeCaption.text} highlight={activeCaption.highlight} />
        </div>
      )}
    </AbsoluteFill>
  );
};
