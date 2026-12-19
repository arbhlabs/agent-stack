import React from 'react';
import {
  AbsoluteFill,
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
const BORDER = '#273142';
const ORANGE = '#F97316';
const AMBER = '#FBBF24';
const GREEN = '#22C55E';
const RED = '#EF4444';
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

const MESSY_NOTES = [
  '"read this"',
  '"remember that"',
  '"which skill?"',
  '"where was the rule?"',
];

const springIn = (frame: number, fps: number, startFrame = 0, damping = 14) =>
  spring({
    frame: Math.max(0, frame - startFrame),
    fps,
    config: {damping, stiffness: 150, mass: 0.7},
  });

const HeaderBadge: React.FC<{label: string; accent?: string}> = ({
  label,
  accent = ORANGE,
}) => (
  <div
    style={{
      display: 'inline-flex',
      alignItems: 'center',
      gap: 10,
      padding: '10px 22px',
      borderRadius: 999,
      background: '#171E29',
      border: `1.5px solid ${accent}`,
      color: accent,
      fontFamily: MONO,
      fontSize: 24,
      fontWeight: 700,
      letterSpacing: 1.4,
      textTransform: 'uppercase',
    }}
  >
    <span
      style={{
        width: 10,
        height: 10,
        borderRadius: 999,
        background: accent,
        display: 'inline-block',
      }}
    />
    {label}
  </div>
);

/**
 * Scene 1 (0 - 2.4s): Four AI chats drowning in repeated instruction piles.
 * Slide-in install.ps1 divider starts at ~1.5s.
 */
const MessyScene: React.FC<{t: number; frame: number; fps: number}> = ({
  t,
  frame,
  fps,
}) => {
  const slide = springIn(frame, fps, Math.round(1.45 * fps), 13);
  return (
    <div style={{width: '100%'}}>
      <div style={{textAlign: 'center', marginBottom: 34}}>
        <HeaderBadge label="4 tools. same briefing." />
        <div
          style={{
            marginTop: 22,
            fontFamily: SANS,
            fontSize: 64,
            fontWeight: 800,
            lineHeight: 1.08,
            color: TEXT,
            letterSpacing: -1.5,
          }}
        >
          Stop rebuilding
          <br />
          <span style={{color: ORANGE}}>the same brain.</span>
        </div>
      </div>

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: '1fr 1fr',
          gap: 22,
          position: 'relative',
        }}
      >
        {CLIENTS.map((c, idx) => {
          const wobble = Math.sin(t * 7 + idx * 1.4) * 3;
          const fadeOut = interpolate(slide, [0, 1], [1, 0.72]);
          return (
            <div
              key={c.name}
              style={{
                background: CARD,
                border: `2px solid ${BORDER}`,
                borderRadius: 24,
                padding: '24px 22px',
                transform: `translateY(${wobble}px)`,
                opacity: fadeOut,
                height: 270,
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
                position: 'relative',
                overflow: 'hidden',
              }}
            >
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <span
                  style={{
                    fontFamily: SANS,
                    fontSize: 32,
                    fontWeight: 700,
                    color: TEXT,
                  }}
                >
                  {c.name}
                </span>
                <span
                  style={{
                    fontFamily: MONO,
                    fontSize: 18,
                    color: AMBER,
                  }}
                >
                  {c.tag}
                </span>
              </div>
              <div style={{display: 'flex', flexDirection: 'column', gap: 10}}>
                {MESSY_NOTES.map((note, ni) => (
                  <div
                    key={note}
                    style={{
                      background: '#1E2633',
                      border: '1px solid #334155',
                      borderRadius: 10,
                      padding: '8px 12px',
                      fontFamily: MONO,
                      fontSize: 20,
                      color: '#CBD5E1',
                      transform: `rotate(${((idx + ni) % 2 === 0 ? -1 : 1) * 1.4}deg)`,
                    }}
                  >
                    {note}
                  </div>
                ))}
              </div>
            </div>
          );
        })}

        {slide > 0.02 && (
          <div
            style={{
              position: 'absolute',
              left: 36,
              right: 36,
              top: '50%',
              transform: `translateY(${interpolate(slide, [0, 1], [160, -50])}%) scale(${interpolate(slide, [0, 1], [0.88, 1])})`,
              background: ORANGE,
              borderRadius: 22,
              padding: '26px 34px',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              border: '3px solid #FED7AA',
            }}
          >
            <div>
              <div
                style={{
                  fontFamily: MONO,
                  fontSize: 20,
                  fontWeight: 700,
                  color: '#431407',
                  textTransform: 'uppercase',
                  letterSpacing: 1.5,
                }}
              >
                One installer
              </div>
              <div
                style={{
                  fontFamily: MONO,
                  fontSize: 40,
                  fontWeight: 800,
                  color: '#0B0F14',
                }}
              >
                .\install.ps1
              </div>
            </div>
            <div
              style={{
                background: '#0B0F14',
                color: AMBER,
                padding: '12px 22px',
                borderRadius: 14,
                fontFamily: MONO,
                fontSize: 26,
                fontWeight: 700,
              }}
            >
              RUN -&gt;
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

/**
 * Scene 2 (2.4 - 6.4s): Messy piles fold into 4 core modules.
 */
const FoldScene: React.FC<{frame: number; fps: number; start: number}> = ({
  frame,
  fps,
  start,
}) => {
  const f = frame - Math.round(start * fps);
  const modules = [
    {title: 'Shared Brain', desc: 'Obsidian or plain Markdown', accent: ORANGE},
    {title: '12 Lazy Skills', desc: 'Loaded only when matched', accent: AMBER},
    {title: 'Checkpoints', desc: 'Atomic, redacted, restore-once', accent: GREEN},
    {title: 'Usage Router', desc: 'One model family per job', accent: '#38BDF8'},
  ];
  return (
    <div style={{width: '100%'}}>
      <div style={{textAlign: 'center', marginBottom: 42}}>
        <HeaderBadge label="Agent Stack v0.1.0" />
        <div
          style={{
            marginTop: 24,
            fontFamily: SANS,
            fontSize: 64,
            fontWeight: 800,
            color: TEXT,
            letterSpacing: -1.5,
            lineHeight: 1.08,
          }}
        >
          Four piles fold into
          <br />
          <span style={{color: AMBER}}>one clean core.</span>
        </div>
      </div>

      <div style={{display: 'flex', flexDirection: 'column', gap: 22}}>
        {modules.map((m, i) => {
          const p = springIn(f, fps, i * 6, 14);
          return (
            <div
              key={m.title}
              style={{
                background: CARD,
                border: `2px solid ${BORDER}`,
                borderLeft: `8px solid ${m.accent}`,
                borderRadius: 22,
                padding: '28px 34px',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                transform: `translateX(${interpolate(p, [0, 1], [-80, 0])}px)`,
                opacity: interpolate(p, [0, 1], [0, 1]),
              }}
            >
              <div>
                <div
                  style={{
                    fontFamily: SANS,
                    fontSize: 38,
                    fontWeight: 800,
                    color: TEXT,
                  }}
                >
                  {m.title}
                </div>
                <div
                  style={{
                    fontFamily: MONO,
                    fontSize: 24,
                    color: MUTED,
                    marginTop: 6,
                  }}
                >
                  {m.desc}
                </div>
              </div>
              <div
                style={{
                  fontFamily: MONO,
                  fontSize: 26,
                  fontWeight: 700,
                  color: m.accent,
                  background: '#0F141C',
                  border: `1.5px solid ${m.accent}`,
                  padding: '10px 18px',
                  borderRadius: 12,
                }}
              >
                CORE
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

/**
 * Scene 3 (6.4 - 10.2s): Animated "context card" traveling from Brain to all 4 clients.
 */
const FlowScene: React.FC<{t: number; start: number; frame: number; fps: number}> = ({
  t,
  start,
  frame,
  fps,
}) => {
  const localT = Math.max(0, t - start);
  const pulse = (localT * 0.9) % 1;
  const enter = springIn(frame - Math.round(start * fps), fps, 0, 15);
  return (
    <div style={{width: '100%', textAlign: 'center'}}>
      <HeaderBadge label="Sync by design" accent={AMBER} />
      <div
        style={{
          marginTop: 22,
          marginBottom: 42,
          fontFamily: SANS,
          fontSize: 60,
          fontWeight: 800,
          color: TEXT,
          letterSpacing: -1.4,
          lineHeight: 1.08,
        }}
      >
        One context card.
        <br />
        <span style={{color: ORANGE}}>Every client reads it.</span>
      </div>

      {/* Central Brain hub */}
      <div
        style={{
          margin: '0 auto',
          width: 460,
          background: '#17202E',
          border: `3px solid ${ORANGE}`,
          borderRadius: 28,
          padding: '28px 32px',
          transform: `scale(${interpolate(enter, [0, 1], [0.88, 1])})`,
        }}
      >
        <div
          style={{
            fontFamily: MONO,
            fontSize: 22,
            color: AMBER,
            fontWeight: 700,
          }}
        >
          SHARED BRAIN
        </div>
        <div
          style={{
            fontFamily: MONO,
            fontSize: 32,
            color: TEXT,
            fontWeight: 800,
            marginTop: 8,
          }}
        >
          BRAIN_CONTEXT.md
        </div>
      </div>

      {/* Animated traveling context card */}
      <div
        style={{
          height: 150,
          position: 'relative',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <div
          style={{
            position: 'absolute',
            top: 0,
            bottom: 0,
            width: 4,
            background: BORDER,
          }}
        />
        <div
          style={{
            transform: `translateY(${interpolate(pulse, [0, 1], [-48, 48])}px)`,
            background: ORANGE,
            color: '#0B0F14',
            fontFamily: MONO,
            fontSize: 22,
            fontWeight: 800,
            padding: '10px 26px',
            borderRadius: 999,
            border: '2px solid #FED7AA',
          }}
        >
          CONTEXT CARD
        </div>
      </div>

      {/* Four client destinations */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: '1fr 1fr',
          gap: 20,
        }}
      >
        {CLIENTS.map((c, idx) => {
          const active = Math.floor((localT * 1.8) % 4) === idx;
          return (
            <div
              key={c.name}
              style={{
                background: CARD,
                border: `2.5px solid ${active ? ORANGE : BORDER}`,
                borderRadius: 22,
                padding: '28px 24px',
                display: 'flex',
                flexDirection: 'column',
                gap: 8,
              }}
            >
              <div
                style={{
                  fontFamily: SANS,
                  fontSize: 36,
                  fontWeight: 800,
                  color: TEXT,
                }}
              >
                {c.name}
              </div>
              <div
                style={{
                  fontFamily: MONO,
                  fontSize: 22,
                  color: active ? AMBER : GREEN,
                  fontWeight: 700,
                }}
              >
                {active ? 'SYNCED' : 'READY'}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

/**
 * Scene 4 (10.2 - 15.2s): Real measured Antigravity smoke test metric.
 */
const MetricScene: React.FC<{frame: number; fps: number; start: number}> = ({
  frame,
  fps,
  start,
}) => {
  const f = Math.max(0, frame - Math.round(start * fps));
  const barP = springIn(f, fps, 6, 16);
  const currentTokens = Math.round(interpolate(barP, [0, 1], [31202, 20295]));
  return (
    <div style={{width: '100%'}}>
      <div style={{textAlign: 'center', marginBottom: 38}}>
        <HeaderBadge label="One measured smoke test" accent={AMBER} />
        <div
          style={{
            marginTop: 26,
            fontFamily: SANS,
            fontSize: 108,
            fontWeight: 900,
            color: ORANGE,
            letterSpacing: -3,
            lineHeight: 1.0,
          }}
        >
          -10,907
        </div>
        <div
          style={{
            marginTop: 12,
            fontFamily: SANS,
            fontSize: 42,
            fontWeight: 700,
            color: TEXT,
          }}
        >
          fewer tokens (~36% lower)
        </div>
      </div>

      <div
        style={{
          background: CARD,
          border: `2px solid ${BORDER}`,
          borderRadius: 28,
          padding: '40px 38px',
          display: 'flex',
          flexDirection: 'column',
          gap: 32,
        }}
      >
        {/* Before bar */}
        <div>
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              fontFamily: MONO,
              fontSize: 26,
              color: MUTED,
              marginBottom: 14,
            }}
          >
            <span>Before plugin trim</span>
            <span style={{color: TEXT, fontWeight: 700}}>31,202</span>
          </div>
          <div
            style={{
              width: '100%',
              height: 46,
              background: '#0D1219',
              borderRadius: 14,
              overflow: 'hidden',
              border: `1px solid ${BORDER}`,
            }}
          >
            <div
              style={{
                width: '100%',
                height: '100%',
                background: '#475569',
                borderRadius: 14,
              }}
            />
          </div>
        </div>

        {/* After bar */}
        <div>
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              fontFamily: MONO,
              fontSize: 26,
              color: AMBER,
              marginBottom: 14,
            }}
          >
            <span>After plugin trim</span>
            <span style={{fontWeight: 800}}>
              {currentTokens.toLocaleString()}
            </span>
          </div>
          <div
            style={{
              width: '100%',
              height: 46,
              background: '#0D1219',
              borderRadius: 14,
              overflow: 'hidden',
              border: `1px solid ${BORDER}`,
            }}
          >
            <div
              style={{
                width: `${interpolate(barP, [0, 1], [100, 65.04])}%`,
                height: '100%',
                background: ORANGE,
                borderRadius: 14,
              }}
            />
          </div>
        </div>

        <div
          style={{
            borderTop: `1px solid ${BORDER}`,
            paddingTop: 22,
            fontFamily: MONO,
            fontSize: 22,
            color: MUTED,
            textAlign: 'center',
            lineHeight: 1.4,
          }}
        >
          Single no-tool Antigravity Helium Low smoke test
          <br />
          Not a universal guarantee across all setups.
        </div>
      </div>
    </div>
  );
};

/**
 * Scene 5 (15.2 - 19.6s): Doctor screen passing 4 client checks + rollback card.
 */
const DoctorScene: React.FC<{frame: number; fps: number; start: number}> = ({
  frame,
  fps,
  start,
}) => {
  const f = Math.max(0, frame - Math.round(start * fps));
  return (
    <div style={{width: '100%'}}>
      <div style={{textAlign: 'center', marginBottom: 34}}>
        <HeaderBadge label="doctor --json" accent={GREEN} />
        <div
          style={{
            marginTop: 22,
            fontFamily: SANS,
            fontSize: 60,
            fontWeight: 800,
            color: TEXT,
            letterSpacing: -1.4,
          }}
        >
          Checks itself.
          <br />
          <span style={{color: GREEN}}>Rolls back cleanly.</span>
        </div>
      </div>

      <div
        style={{
          background: '#0F151E',
          border: `2px solid ${BORDER}`,
          borderRadius: 26,
          padding: '32px 34px',
          fontFamily: MONO,
          display: 'flex',
          flexDirection: 'column',
          gap: 18,
        }}
      >
        {CLIENTS.map((c, idx) => {
          const p = springIn(f, fps, idx * 5, 14);
          return (
            <div
              key={c.name}
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                padding: '18px 22px',
                background: CARD,
                borderRadius: 16,
                border: `1.5px solid ${BORDER}`,
                opacity: interpolate(p, [0, 1], [0, 1]),
                transform: `translateY(${interpolate(p, [0, 1], [18, 0])}px)`,
              }}
            >
              <span style={{fontSize: 29, color: TEXT, fontWeight: 700}}>
                {c.name.toLowerCase()}
              </span>
              <span
                style={{
                  fontSize: 24,
                  fontWeight: 800,
                  color: '#052E16',
                  background: GREEN,
                  padding: '6px 18px',
                  borderRadius: 999,
                }}
              >
                PASS
              </span>
            </div>
          );
        })}

        <div
          style={{
            marginTop: 10,
            padding: '22px 26px',
            background: '#1C1917',
            border: `2px solid ${AMBER}`,
            borderRadius: 18,
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
          }}
        >
          <div>
            <div style={{fontSize: 20, color: AMBER, fontWeight: 700}}>
              SHA-256 ROLLBACK MANIFEST
            </div>
            <div style={{fontSize: 24, color: TEXT, marginTop: 4}}>
              uninstall restores originals
            </div>
          </div>
          <span style={{fontSize: 24, color: AMBER, fontWeight: 800}}>SAFE</span>
        </div>
      </div>
    </div>
  );
};

/**
 * Scene 6 (19.6 - 23.2s): Light visual joke: scoreboard caught by sanitizer -> PRIVATE / not shipped.
 */
const SanitizerScene: React.FC<{frame: number; fps: number; start: number}> = ({
  frame,
  fps,
  start,
}) => {
  const f = Math.max(0, frame - Math.round(start * fps));
  const bounce = springIn(f, fps, 14, 11);
  return (
    <div style={{width: '100%', textAlign: 'center'}}>
      <HeaderBadge label="sanitize_report --strict" accent={RED} />
      <div
        style={{
          marginTop: 22,
          marginBottom: 40,
          fontFamily: SANS,
          fontSize: 58,
          fontWeight: 800,
          color: TEXT,
          letterSpacing: -1.3,
          lineHeight: 1.08,
        }}
      >
        Public core stays
        <br />
        <span style={{color: ORANGE}}>100% clean.</span>
      </div>

      <div
        style={{
          display: 'flex',
          flexDirection: 'column',
          gap: 28,
          alignItems: 'center',
        }}
      >
        <div
          style={{
            width: '100%',
            background: '#1F1416',
            border: `2.5px solid ${RED}`,
            borderRadius: 24,
            padding: '30px 34px',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            transform: `translateX(${interpolate(bounce, [0, 1], [0, -10])}px) rotate(${interpolate(bounce, [0, 1], [0, -1.5])}deg)`,
          }}
        >
          <div style={{textAlign: 'left'}}>
            <div style={{fontFamily: MONO, fontSize: 22, color: '#FCA5A5'}}>
              boss-scoreboard.md
            </div>
            <div
              style={{
                fontFamily: SANS,
                fontSize: 34,
                fontWeight: 800,
                color: TEXT,
                marginTop: 6,
              }}
            >
              Private points ledger
            </div>
          </div>
          <div
            style={{
              background: RED,
              color: TEXT,
              fontFamily: MONO,
              fontSize: 22,
              fontWeight: 800,
              padding: '10px 20px',
              borderRadius: 12,
            }}
          >
            BLOCKED
          </div>
        </div>

        <div
          style={{
            fontFamily: MONO,
            fontSize: 28,
            color: AMBER,
            fontWeight: 700,
          }}
        >
          routed to external folder
        </div>

        <div
          style={{
            width: '100%',
            background: CARD,
            border: `2px solid ${BORDER}`,
            borderRadius: 24,
            padding: '30px 34px',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
          }}
        >
          <div style={{textAlign: 'left'}}>
            <div style={{fontFamily: MONO, fontSize: 22, color: AMBER}}>
              --private-skills &lt;path&gt;
            </div>
            <div
              style={{
                fontFamily: SANS,
                fontSize: 34,
                fontWeight: 800,
                color: TEXT,
                marginTop: 6,
              }}
            >
              PRIVATE / not shipped
            </div>
          </div>
          <div
            style={{
              border: `2px solid ${GREEN}`,
              color: GREEN,
              fontFamily: MONO,
              fontSize: 22,
              fontWeight: 800,
              padding: '10px 20px',
              borderRadius: 12,
            }}
          >
            0 LEAKS
          </div>
        </div>
      </div>
    </div>
  );
};

/**
 * Scene 7 (23.2 - end): End card held >= 2.5s for readable loop ending.
 */
const EndScene: React.FC<{frame: number; fps: number; start: number}> = ({
  frame,
  fps,
  start,
}) => {
  const f = Math.max(0, frame - Math.round(start * fps));
  const p = springIn(f, fps, 0, 14);
  return (
    <div
      style={{
        width: '100%',
        textAlign: 'center',
        transform: `scale(${interpolate(p, [0, 1], [0.92, 1])})`,
      }}
    >
      <HeaderBadge label="MIT Open Source" accent={ORANGE} />
      <div
        style={{
          marginTop: 34,
          fontFamily: SANS,
          fontSize: 82,
          fontWeight: 900,
          color: TEXT,
          letterSpacing: -2.5,
          lineHeight: 1.02,
        }}
      >
        AGENT STACK
      </div>
      <div
        style={{
          marginTop: 28,
          fontFamily: SANS,
          fontSize: 48,
          fontWeight: 700,
          color: ORANGE,
          lineHeight: 1.2,
        }}
      >
        one install.
        <br />
        your workflow follows.
      </div>

      <div
        style={{
          marginTop: 48,
          background: CARD,
          border: `2.5px solid ${ORANGE}`,
          borderRadius: 22,
          padding: '28px 34px',
          display: 'inline-block',
        }}
      >
        <div
          style={{
            fontFamily: MONO,
            fontSize: 28,
            fontWeight: 700,
            color: AMBER,
          }}
        >
          github.com/arbhlabs/agent-stack
        </div>
      </div>

      <div
        style={{
          marginTop: 26,
          fontFamily: MONO,
          fontSize: 22,
          color: MUTED,
        }}
      >
        Claude · Codex · Copilot · Antigravity
      </div>
    </div>
  );
};

export const Reel: React.FC<ReelProps> = ({layer = 'all'}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const sc = timeline.scenes;

  const showScenes = layer === 'all' || layer === 'scenes';
  const showCaptions = layer === 'all' || layer === 'captions';

  const activeCaption = timeline.captions.find(
    (c: {start: number; end: number; text: string}) =>
      t >= c.start && t <= c.end,
  );

  // Subtle solid dark background only when rendering 'all' so separate layer masks stay pure black.
  return (
    <AbsoluteFill style={{backgroundColor: layer === 'all' ? BG : '#000000'}}>
      {/* Subtle top progress bar in 'all' mode only */}
      {layer === 'all' && (
        <div
          style={{
            position: 'absolute',
            top: 44,
            left: 72,
            right: 72,
            height: 6,
            background: '#1E293B',
            borderRadius: 99,
            overflow: 'hidden',
          }}
        >
          <div
            style={{
              height: '100%',
              width: `${Math.min(100, (t / timeline.total) * 100)}%`,
              background: ORANGE,
            }}
          />
        </div>
      )}

      {/* Scene lane strictly inside x: 72..900 (keeps clear of x>918 when y>1000) and y: 120..1210 */}
      {showScenes && (
        <div
          style={{
            position: 'absolute',
            left: 72,
            right: 168,
            top: 128,
            height: 1080,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          {t < sc.messy_end && <MessyScene t={t} frame={frame} fps={fps} />}
          {t >= sc.messy_end && t < sc.install_end && (
            <FoldScene frame={frame} fps={fps} start={sc.messy_end} />
          )}
          {t >= sc.install_end && t < sc.brain_end && (
            <FlowScene t={t} start={sc.install_end} frame={frame} fps={fps} />
          )}
          {t >= sc.brain_end && t < sc.metric_end && (
            <MetricScene frame={frame} fps={fps} start={sc.brain_end} />
          )}
          {t >= sc.metric_end && t < sc.doctor_end && (
            <DoctorScene frame={frame} fps={fps} start={sc.metric_end} />
          )}
          {t >= sc.doctor_end && t < sc.sanitizer_end && (
            <SanitizerScene frame={frame} fps={fps} start={sc.doctor_end} />
          )}
          {t >= sc.sanitizer_end && (
            <EndScene frame={frame} fps={fps} start={sc.sanitizer_end} />
          )}
        </div>
      )}

      {/* Caption lane strictly inside x: 72..900 and y: 1320..1490 (zero overlap with scenes, zero intrusion below 1536) */}
      {showCaptions && activeCaption && (
        <div
          style={{
            position: 'absolute',
            left: 72,
            right: 168,
            top: 1320,
            height: 150,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <div
            style={{
              background: '#11161F',
              border: `2px solid ${ORANGE}`,
              borderRadius: 18,
              padding: '16px 30px',
              fontFamily: SANS,
              fontSize: 40,
              fontWeight: 800,
              color: TEXT,
              textAlign: 'center',
              letterSpacing: -0.4,
            }}
          >
            {activeCaption.text}
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
};
