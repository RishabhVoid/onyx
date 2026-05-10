"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

export default function LandingPage() {
    const [scrollY, setScrollY] = useState(0);

    useEffect(() => {
        const onScroll = () => setScrollY(window.scrollY);
        window.addEventListener("scroll", onScroll, { passive: true });
        return () => window.removeEventListener("scroll", onScroll);
    }, []);

    return (
        <div
            style={{
                background: "#08080f",
                marginTop: "5rem",
                maxHeight: "90dvh",
                overflowY: "scroll",
                color: "#f0f0f8",
                fontFamily: "'Inter', -apple-system, sans-serif",
            }}
        >
            <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Inter:ital,wght@0,300;0,400;0,500;0,600;0,700;0,800;0,900;1,300&display=swap');
        * { box-sizing: border-box; margin: 0; padding: 0; }
        html, body { scroll-behavior: smooth; overflow-x: hidden; }

        @keyframes fadeUp {
          from { opacity: 0; transform: translateY(24px); }
          to   { opacity: 1; transform: translateY(0); }
        }
        @keyframes gradShift {
          0%,100% { background-position: 0% 50%; }
          50% { background-position: 100% 50%; }
        }
        @keyframes pulseDot {
          0%,100% { opacity: 1; }
          50% { opacity: 0.3; }
        }

        .fadeup { animation: fadeUp 0.9s cubic-bezier(.22,1,.36,1) both; }
        .delay1 { animation-delay: 0.15s; }
        .delay2 { animation-delay: 0.3s; }
        .delay3 { animation-delay: 0.45s; }
        .delay4 { animation-delay: 0.6s; }

        .badge {
          display: inline-flex;
          align-items: center;
          gap: 7px;
          padding: 6px 14px;
          border-radius: 999px;
          background: rgba(168,85,247,0.1);
          border: 1px solid rgba(168,85,247,0.25);
          font-size: 11px;
          font-weight: 600;
          color: #c084fc;
          letter-spacing: 0.1em;
          text-transform: uppercase;
        }

        .dot {
          width: 5px;
          height: 5px;
          border-radius: 50%;
          background: #a855f7;
          animation: pulseDot 2s ease-in-out infinite;
        }

        .headline {
          font-size: clamp(3rem, 7vw, 6.5rem);
          font-weight: 900;
          line-height: 0.94;
          letter-spacing: -0.05em;
          background: linear-gradient(160deg, #ffffff 0%, #e9d5ff 40%, #a855f7 80%, #ec4899 100%);
          background-size: 300% 300%;
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          animation: gradShift 8s ease infinite;
        }

        .sub {
          font-size: clamp(0.95rem, 1.8vw, 1.05rem);
          color: rgba(255,255,255,0.42);
          line-height: 1.75;
          font-weight: 400;
          max-width: 540px;
        }

        .btn-primary {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          min-height: 46px;
          padding: 0 22px;
          border-radius: 999px;
          background: linear-gradient(135deg, #9333ea, #7c3aed, #4f46e5);
          color: #fff;
          font-weight: 700;
          font-size: 14px;
          text-decoration: none;
          box-shadow: 0 0 0 1px rgba(168,85,247,0.3), 0 8px 32px rgba(147,51,234,0.35);
          transition: transform 0.2s, box-shadow 0.2s;
          letter-spacing: -0.01em;
          white-space: nowrap;
        }

        .btn-primary:hover {
          transform: translateY(-2px);
          box-shadow: 0 0 0 1px rgba(168,85,247,0.45), 0 12px 40px rgba(147,51,234,0.5);
        }

        .btn-ghost {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          min-height: 46px;
          padding: 0 22px;
          border-radius: 999px;
          background: rgba(255,255,255,0.04);
          border: 1px solid rgba(255,255,255,0.12);
          color: rgba(255,255,255,0.72);
          font-weight: 600;
          font-size: 14px;
          text-decoration: none;
          transition: border-color 0.2s, color 0.2s, transform 0.2s, background 0.2s;
          backdrop-filter: blur(8px);
          white-space: nowrap;
        }

        .btn-ghost:hover {
          border-color: rgba(255,255,255,0.24);
          background: rgba(255,255,255,0.06);
          color: #fff;
          transform: translateY(-2px);
        }

        .nav-link {
          color: rgba(255,255,255,0.48);
          text-decoration: none;
          font-size: 14px;
          font-weight: 500;
          transition: color 0.2s;
        }

        .nav-link:hover {
          color: rgba(255,255,255,0.88);
        }

        .fcard {
          background: rgba(255,255,255,0.025);
          border: 1px solid rgba(255,255,255,0.07);
          border-radius: 20px;
          padding: 30px;
          transition: border-color 0.3s, transform 0.3s;
        }

        .fcard:hover {
          border-color: rgba(168,85,247,0.3);
          transform: translateY(-4px);
        }

        .icon-pill {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          width: 44px;
          height: 44px;
          border-radius: 12px;
          font-size: 20px;
          margin-bottom: 16px;
        }

        @media (max-width: 980px) {
          .hero-grid,
          .how-grid {
            grid-template-columns: 1fr !important;
          }

          .hero-copy {
            text-align: center;
            align-items: center !important;
          }

          .hero-copy .sub {
            margin: 0 auto;
          }

          .hero-actions {
            justify-content: center !important;
          }

          .nav-links {
            display: none !important;
          }
        }

        @media (max-width: 640px) {
          .page-pad {
            padding-left: 20px !important;
            padding-right: 20px !important;
          }

          .hero-shell {
            min-height: auto !important;
            padding-top: 120px !important;
            padding-bottom: 48px !important;
          }

          .hero-model {
            min-height: 420px !important;
          }

          .hero-model-frame {
            inset: -22px !important;
          }

          .cta-card {
            padding: 56px 24px !important;
          }

          .top-nav {
            padding: 14px 20px !important;
          }
        }
      `}</style>

            <nav
                className="top-nav"
                style={{
                    position: "fixed",
                    top: 0,
                    left: 0,
                    right: 0,
                    zIndex: 200,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    padding: "16px 40px",
                    background: "rgba(8,8,15,0.5)",
                    backdropFilter: "blur(20px)",
                    borderBottom: "1px solid rgba(255,255,255,0.05)",
                }}
            >
                <div style={{ display: "flex", alignItems: "center", gap: 9 }}>
                    <div
                        style={{
                            width: 30,
                            height: 30,
                            borderRadius: 8,
                            background: "linear-gradient(135deg,#9333ea,#4f46e5)",
                            display: "flex",
                            alignItems: "center",
                            justifyContent: "center",
                            fontSize: 14,
                            boxShadow: "0 0 16px rgba(147,51,234,0.5)",
                        }}
                    >
                        ✦
                    </div>
                    <span
                        style={{
                            fontSize: 15,
                            fontWeight: 800,
                            letterSpacing: "-0.03em",
                            background: "linear-gradient(135deg,#fff 40%,#c084fc)",
                            WebkitBackgroundClip: "text",
                            WebkitTextFillColor: "transparent",
                        }}
                    >
                        ONYX
                    </span>
                </div>

                <div className="nav-links" style={{ display: "flex", gap: 32 }}>
                    <a href="#features" className="nav-link">
                        Features
                    </a>
                    <a href="#how" className="nav-link">
                        How it works
                    </a>
                    <a href="#stack" className="nav-link">
                        Stack
                    </a>
                </div>

                <Link
                    href="/onyx"
                    className="btn-primary"
                    style={{ minHeight: 40, padding: "0 18px", fontSize: 13 }}
                >
                    Open Console
                </Link>
            </nav>

            <section
                className="hero-shell page-pad"
                style={{
                    position: "relative",
                    width: "100%",
                    minHeight: "100vh",
                    overflow: "hidden",
                    padding: "120px 48px 64px",
                }}
            >
                <div
                    className="hero-grid"
                    style={{
                        position: "relative",
                        zIndex: 2,
                        maxWidth: 1240,
                        margin: "0 auto",
                        minHeight: "calc(100vh - 184px)",
                        display: "grid",
                        gridTemplateColumns: "minmax(0, 1.05fr) minmax(0, 0.95fr)",
                        gap: 36,
                        alignItems: "center",
                    }}
                >
                    <div
                        className="hero-copy"
                        style={{
                            display: "flex",
                            flexDirection: "column",
                            alignItems: "flex-start",
                        }}
                    >
                        <div className="badge fadeup" style={{ marginBottom: 24 }}>
                            <span className="dot" />
                            AI-Powered RAG Platform
                        </div>

                        <h1 className="headline fadeup delay1" style={{ marginBottom: 22 }}>
                            New Eyes
                            <br />
                            For Data.
                        </h1>

                        <p className="sub fadeup delay2" style={{ marginBottom: 34 }}>
                            Ingest any codebase, document, or website. Ask anything. Get
                            grounded answers with source citations instantly.
                        </p>

                        <div
                            className="hero-actions fadeup delay3"
                            style={{
                                display: "flex",
                                gap: 12,
                                flexWrap: "wrap",
                                justifyContent: "flex-start",
                            }}
                        >
                            <Link href="/onyx" className="btn-primary">
                                Launch Console
                            </Link>
                            <a href="#features" className="btn-ghost">
                                See how it works
                            </a>
                        </div>
                    </div>

                    <div
                        className="hero-model"
                        style={{
                            position: "relative",
                            minHeight: 560,
                            borderRadius: 28,
                            overflow: "hidden",
                            border: "1px solid rgba(255,255,255,0.07)",
                            background:
                                "radial-gradient(circle at top, rgba(147,51,234,0.12), rgba(79,70,229,0.04) 35%, rgba(255,255,255,0.02) 100%)",
                            boxShadow: "0 40px 120px rgba(0,0,0,0.35)",
                        }}
                    >
                        <iframe
                            src="https://my.spline.design/robotfollowcursorforlandingpage-zcsOreDjFoN4CQ7wvPa981YS/"
                            title="3D Robot"
                            allow="autoplay"
                            style={{
                                position: "absolute",
                                top: -28,
                                left: -28,
                                width: "calc(100% + 56px)",
                                height: "calc(100% + 56px)",
                                border: "none",
                                opacity: Math.max(0.35, 1 - scrollY / 700),
                            }}
                        />
                        <div
                            className="hero-model-frame"
                            aria-hidden
                            style={{
                                position: "absolute",
                                inset: -28,
                                pointerEvents: "none",
                                boxShadow: "inset 0 0 0 9999px rgba(8,8,15,0)",
                                borderRadius: 36,
                            }}
                        />
                    </div>
                </div>
            </section>

            <section
                id="features"
                className="page-pad"
                style={{ maxWidth: 1160, margin: "0 auto", padding: "100px 48px" }}
            >
                <div style={{ textAlign: "center", marginBottom: 64 }}>
                    <p
                        style={{
                            fontSize: 11,
                            fontWeight: 700,
                            letterSpacing: "0.15em",
                            textTransform: "uppercase",
                            color: "#a855f7",
                            marginBottom: 14,
                        }}
                    >
                        What it does
                    </p>
                    <h2
                        style={{
                            fontSize: "clamp(2rem,5vw,3.5rem)",
                            fontWeight: 900,
                            letterSpacing: "-0.04em",
                            lineHeight: 1.05,
                            background: "linear-gradient(135deg,#fff 50%,#a855f7)",
                            WebkitBackgroundClip: "text",
                            WebkitTextFillColor: "transparent",
                            marginBottom: 16,
                        }}
                    >
                        Intelligence in every byte.
                    </h2>
                    <p
                        style={{
                            maxWidth: 440,
                            margin: "0 auto",
                            fontSize: 15,
                            color: "rgba(255,255,255,0.38)",
                            lineHeight: 1.75,
                        }}
                    >
                        Stop copy-pasting into ChatGPT. Onyx gives your AI permanent,
                        structured access to everything you&apos;ve built or read.
                    </p>
                </div>

                <div
                    style={{
                        display: "grid",
                        gridTemplateColumns: "repeat(auto-fit,minmax(290px,1fr))",
                        gap: 18,
                    }}
                >
                    {FEATURES.map((f) => (
                        <div key={f.title} className="fcard">
                            <div className="icon-pill" style={{ background: f.bg }}>
                                {f.icon}
                            </div>
                            <h3
                                style={{
                                    fontSize: 16,
                                    fontWeight: 700,
                                    marginBottom: 9,
                                    letterSpacing: "-0.02em",
                                }}
                            >
                                {f.title}
                            </h3>
                            <p
                                style={{
                                    fontSize: 13.5,
                                    color: "rgba(255,255,255,0.4)",
                                    lineHeight: 1.7,
                                }}
                            >
                                {f.desc}
                            </p>
                        </div>
                    ))}
                </div>
            </section>

            <section
                id="how"
                className="how-grid page-pad"
                style={{
                    borderTop: "1px solid rgba(255,255,255,0.05)",
                    maxWidth: 1160,
                    margin: "0 auto",
                    padding: "100px 48px",
                    display: "grid",
                    gridTemplateColumns: "1fr 1fr",
                    gap: 80,
                    alignItems: "center",
                }}
            >
                <div>
                    <p
                        style={{
                            fontSize: 11,
                            fontWeight: 700,
                            letterSpacing: "0.15em",
                            textTransform: "uppercase",
                            color: "#a855f7",
                            marginBottom: 14,
                        }}
                    >
                        How it works
                    </p>
                    <h2
                        style={{
                            fontSize: "clamp(1.8rem,4vw,3rem)",
                            fontWeight: 900,
                            letterSpacing: "-0.04em",
                            lineHeight: 1.1,
                            marginBottom: 48,
                            background: "linear-gradient(135deg,#fff 60%,#c084fc)",
                            WebkitBackgroundClip: "text",
                            WebkitTextFillColor: "transparent",
                        }}
                    >
                        Three steps
                        <br />
                        to total recall.
                    </h2>
                    <div style={{ display: "flex", flexDirection: "column", gap: 32 }}>
                        {STEPS.map((s, i) => (
                            <div
                                key={s.title}
                                style={{ display: "flex", gap: 18, alignItems: "flex-start" }}
                            >
                                <div
                                    style={{
                                        width: 38,
                                        height: 38,
                                        borderRadius: 11,
                                        flexShrink: 0,
                                        background: "rgba(168,85,247,0.12)",
                                        border: "1px solid rgba(168,85,247,0.28)",
                                        display: "flex",
                                        alignItems: "center",
                                        justifyContent: "center",
                                        fontSize: 14,
                                        fontWeight: 800,
                                        color: "#c084fc",
                                    }}
                                >
                                    {i + 1}
                                </div>
                                <div>
                                    <div
                                        style={{
                                            fontSize: 15,
                                            fontWeight: 700,
                                            marginBottom: 5,
                                            letterSpacing: "-0.02em",
                                        }}
                                    >
                                        {s.title}
                                    </div>
                                    <div
                                        style={{
                                            fontSize: 13.5,
                                            color: "rgba(255,255,255,0.4)",
                                            lineHeight: 1.65,
                                        }}
                                    >
                                        {s.desc}
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>

                <div
                    style={{
                        background: "rgba(255,255,255,0.025)",
                        border: "1px solid rgba(255,255,255,0.07)",
                        borderRadius: 20,
                        overflow: "hidden",
                        fontFamily: "'JetBrains Mono','Fira Code',monospace",
                    }}
                >
                    <div
                        style={{
                            padding: "12px 18px",
                            borderBottom: "1px solid rgba(255,255,255,0.06)",
                            display: "flex",
                            alignItems: "center",
                            gap: 7,
                        }}
                    >
                        {["#ff5f57", "#febc2e", "#28c840"].map((c) => (
                            <div
                                key={c}
                                style={{
                                    width: 10,
                                    height: 10,
                                    borderRadius: "50%",
                                    background: c,
                                }}
                            />
                        ))}
                        <span
                            style={{
                                fontSize: 11,
                                color: "rgba(255,255,255,0.18)",
                                marginLeft: 10,
                            }}
                        >
                            onyx console
                        </span>
                    </div>
                    <div
                        style={{ padding: "22px 26px", lineHeight: 2.1, fontSize: 12.5 }}
                    >
                        <div style={{ color: "rgba(255,255,255,0.22)" }}>
                            # 1. Ingest a GitHub repo
                        </div>
                        <div>
                            <span style={{ color: "#a855f7" }}>POST</span>
                            <span style={{ color: "rgba(255,255,255,0.5)" }}> /ingest</span>
                        </div>
                        <div style={{ color: "#10b981", paddingLeft: 14 }}>
                            {`{ "sources": ["github.com/you/repo"] }`}
                        </div>
                        <br />
                        <div style={{ color: "rgba(255,255,255,0.22)" }}>
                            # 2. Ask anything
                        </div>
                        <div>
                            <span style={{ color: "#a855f7" }}>POST</span>
                            <span style={{ color: "rgba(255,255,255,0.5)" }}> /answer</span>
                        </div>
                        <div style={{ color: "#10b981", paddingLeft: 14 }}>
                            {`{ "query": "How does auth work?" }`}
                        </div>
                        <br />
                        <div style={{ color: "rgba(255,255,255,0.22)" }}>
                            # 3. Grounded answer returned
                        </div>
                        <div>
                            <span style={{ color: "#fbbf24" }}>→</span>
                            <span style={{ color: "rgba(255,255,255,0.55)" }}>
                                {" "}
                                &quot;Auth uses JWT in middleware.ts:42...&quot;
                            </span>
                        </div>
                    </div>
                </div>
            </section>

            <section
                className="page-pad"
                style={{ maxWidth: 1160, margin: "0 auto 120px", padding: "0 48px" }}
            >
                <div
                    className="cta-card"
                    style={{
                        position: "relative",
                        overflow: "hidden",
                        background:
                            "linear-gradient(135deg, rgba(147,51,234,0.14) 0%, rgba(79,70,229,0.10) 100%)",
                        border: "1px solid rgba(147,51,234,0.2)",
                        borderRadius: 28,
                        padding: "80px 60px",
                        textAlign: "center",
                    }}
                >
                    <div
                        aria-hidden
                        style={{
                            position: "absolute",
                            top: "-40%",
                            left: "50%",
                            transform: "translateX(-50%)",
                            width: 500,
                            height: 500,
                            borderRadius: "50%",
                            background:
                                "radial-gradient(circle, rgba(147,51,234,0.2) 0%, transparent 70%)",
                            pointerEvents: "none",
                        }}
                    />
                    <p
                        style={{
                            fontSize: 11,
                            fontWeight: 700,
                            letterSpacing: "0.15em",
                            textTransform: "uppercase",
                            color: "#a855f7",
                            marginBottom: 20,
                        }}
                    >
                        Ready?
                    </p>
                    <h2
                        style={{
                            fontSize: "clamp(2rem,5vw,3.5rem)",
                            fontWeight: 900,
                            letterSpacing: "-0.04em",
                            lineHeight: 1.05,
                            marginBottom: 18,
                            background: "linear-gradient(135deg,#fff 40%,#c084fc)",
                            WebkitBackgroundClip: "text",
                            WebkitTextFillColor: "transparent",
                        }}
                    >
                        Start asking questions
                        <br />
                        your data can answer.
                    </h2>
                    <p
                        style={{
                            maxWidth: 400,
                            margin: "0 auto 40px",
                            fontSize: 15,
                            color: "rgba(255,255,255,0.38)",
                            lineHeight: 1.7,
                        }}
                    >
                        No config. No infrastructure. Open the console and start ingesting
                        in seconds.
                    </p>
                    <Link
                        href="/onyx"
                        className="btn-primary"
                        style={{ minHeight: 50, padding: "0 28px", fontSize: 15 }}
                    >
                        Launch Onyx Console
                    </Link>
                </div>
            </section>

            <footer
                className="page-pad"
                style={{
                    borderTop: "1px solid rgba(255,255,255,0.04)",
                    padding: "28px 48px",
                    zIndex: 10,
                    position: "relative",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    flexWrap: "wrap",
                    gap: 12,
                    fontSize: 13,
                    color: "rgba(255,255,255,0.18)",
                }}
            >
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <span>✦</span>
                    <span style={{ fontWeight: 700 }}>ONYX</span>
                </div>
                <Link
                    href="/onyx"
                    style={{
                        color: "rgba(168,85,247,0.6)",
                        textDecoration: "none",
                        fontWeight: 600,
                    }}
                >
                    Open App →
                </Link>
            </footer>
        </div>
    );
}

const FEATURES = [
    {
        icon: "🐙",
        title: "GitHub + AI Code Explanations",
        desc: "Every code file gets a plain-English explanation co-embedded with source. Ask how auth works and get the exact code block.",
        bg: "rgba(147,51,234,0.15)",
    },
    {
        icon: "🌐",
        title: "Structured Web Extraction",
        desc: "Heading-aware DOM parsing creates section chunks with breadcrumb metadata. A page AI summary is always the first result.",
        bg: "rgba(59,130,246,0.15)",
    },
    {
        icon: "📄",
        title: "PDF, DOCX, CSV & More",
        desc: "Upload any file. GPT-4o describes tables and diagrams so they're fully searchable in natural language.",
        bg: "rgba(16,185,129,0.15)",
    },
    {
        icon: "⚡",
        title: "Hybrid Dense + Sparse Retrieval",
        desc: "ChromaDB vector search fused with BM25 keyword matching. Two signals, one ranked list — best of both worlds.",
        bg: "rgba(245,158,11,0.15)",
    },
    {
        icon: "💬",
        title: "Grounded RAG Chat",
        desc: "Every answer cites the exact chunks it used. No hallucination — just your data, right back at you.",
        bg: "rgba(239,68,68,0.15)",
    },
    {
        icon: "🗂️",
        title: "Multi-Project Workspaces",
        desc: "Isolated ChromaDB collections per project. Keep client work, personal notes, and codebases completely separate.",
        bg: "rgba(168,85,247,0.15)",
    },
];

const STEPS = [
    {
        title: "Connect your sources",
        desc: "Drop files, paste a GitHub URL, or link any docs site. Onyx handles crawling, chunking, and storage automatically.",
    },
    {
        title: "Onyx ingests & enriches",
        desc: "Code gets AI explanations. Web pages are structured by heading. Everything is embedded with OpenAI text-embedding-3-small.",
    },
    {
        title: "Ask anything, get grounded answers",
        desc: "Hybrid retrieval finds the most relevant chunks. GPT-4o assembles a precise answer with source citations.",
    },
];
