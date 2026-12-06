import React from "react";
import { FaFileInvoiceDollar, FaFlask, FaHeartbeat, FaPills, FaUserMd } from "react-icons/fa";

/*
 * The login page illustration: a clinician at her laptop, with EasyMed in the
 * middle moving data around the hospital. Readings leave the bedside monitor,
 * reach the doctor's desk, the lab and the pharmacy, and the pharmacy's
 * charges reach billing -- shown as pulses running along the lines.
 *
 * One SVG so the whole scene scales together. The cards are HTML inside
 * <foreignObject> so they can use the app's fonts, Tailwind and icons. Motion
 * is switched off for people who ask their OS for reduced motion (see
 * .interop-* in globals.css).
 */

const NAVY = "#212751";
const TEAL = "#43a3c7";

// Each flow runs in the direction the data travels.
const FLOWS = [
  { id: "flow-monitor", d: "M214 88 C 300 88, 320 150, 366 150", begin: "0s" },
  { id: "flow-doctor", d: "M434 150 C 490 150, 510 88, 586 88", begin: "0.6s" },
  { id: "flow-lab", d: "M380 178 C 330 240, 260 344, 196 344", begin: "1.1s" },
  { id: "flow-pharmacy", d: "M420 178 C 470 240, 540 344, 604 344", begin: "1.4s" },
  { id: "flow-billing", d: "M694 392 C 694 450, 686 482, 686 536", begin: "2s" },
];

// Where a line meets a card: a small dot that pulses.
const PORTS = [
  [214, 88], [586, 88], [196, 344], [604, 344], [694, 392], [686, 536],
];

const Card = ({ x, y, w, h, children }) => (
  // Padded so the card's shadow is not clipped by the foreignObject's box.
  <foreignObject x={x - 10} y={y - 10} width={w + 20} height={h + 20}>
    <div className="p-[10px] h-full">
      <div className="bg-white rounded-xl shadow-lg h-full px-3 py-2 text-primary">{children}</div>
    </div>
  </foreignObject>
);

const CardTitle = ({ icon: Icon, title, tone = "text-primary_light" }) => (
  <div className="flex items-center gap-2">
    <span className={`flex items-center justify-center w-6 h-6 rounded-md bg-light ${tone}`}>
      <Icon size={12} />
    </span>
    <span className="text-xs font-semibold">{title}</span>
  </div>
);

const Clinician = () => (
  <g>
    {/* armchair */}
    <rect x="300" y="520" width="10" height="36" rx="3" fill="#B07D4F" />
    <rect x="490" y="520" width="10" height="36" rx="3" fill="#B07D4F" />
    <rect x="290" y="330" width="220" height="150" rx="46" fill="#C8CEDC" />
    <rect x="272" y="450" width="256" height="74" rx="30" fill="#D9DEE8" />
    <rect x="252" y="405" width="62" height="120" rx="30" fill="#BCC3D3" />
    <rect x="486" y="405" width="62" height="120" rx="30" fill="#BCC3D3" />

    {/* hair, behind */}
    <ellipse cx="400" cy="262" rx="42" ry="44" fill="#2F2A3D" />
    <rect x="360" y="262" width="80" height="72" rx="22" fill="#2F2A3D" />

    {/* coat and scrubs */}
    <path d="M352 330 Q400 312 448 330 L462 448 Q400 462 338 448 Z" fill="#FFFFFF" stroke="#E2E6EF" strokeWidth="2" />
    <path d="M384 318 L400 352 L416 318 Z" fill={TEAL} />
    <path d="M384 318 L392 400 M416 318 L408 400" stroke="#E2E6EF" strokeWidth="2" fill="none" />

    {/* neck and head */}
    <rect x="391" y="294" width="18" height="26" rx="6" fill="#E8B894" />
    <circle cx="400" cy="268" r="32" fill="#F3C9A6" />
    <path d="M368 262 Q372 228 402 230 Q430 230 434 258 Q414 244 392 246 Q378 250 368 262 Z" fill="#2F2A3D" />
    <circle cx="389" cy="272" r="3" fill="#2F2A3D" />
    <circle cx="411" cy="272" r="3" fill="#2F2A3D" />
    <circle cx="383" cy="282" r="5" fill="#F0A98C" opacity="0.5" />
    <circle cx="417" cy="282" r="5" fill="#F0A98C" opacity="0.5" />
    <path d="M392 285 Q400 291 408 285" stroke="#B5653F" strokeWidth="2" fill="none" strokeLinecap="round" />

    {/* stethoscope */}
    <path d="M384 320 Q376 356 392 370 M416 320 Q424 356 408 370 M392 370 Q400 378 408 370" stroke={NAVY} strokeWidth="3" fill="none" strokeLinecap="round" />
    <circle cx="400" cy="377" r="5" fill={NAVY} />

    {/* legs, one crossed over the other */}
    <rect x="350" y="440" width="100" height="40" rx="18" fill={NAVY} />
    <path d="M356 468 L384 468 L392 548 L366 550 Z" fill="#2A3163" />
    <path d="M412 456 Q472 468 456 520 L436 516 Q446 488 404 480 Z" fill="#2A3163" />
    <ellipse cx="379" cy="552" rx="18" ry="7" fill="#1B1F3A" />
    <ellipse cx="452" cy="524" rx="16" ry="7" fill="#1B1F3A" transform="rotate(-20 452 524)" />

    {/* sleeves */}
    <path d="M354 334 Q334 394 350 436 L366 432 Q356 394 370 342 Z" fill="#FFFFFF" stroke="#E2E6EF" strokeWidth="2" />
    <path d="M446 334 Q466 394 450 436 L434 432 Q444 394 430 342 Z" fill="#FFFFFF" stroke="#E2E6EF" strokeWidth="2" />

    {/* laptop, seen from behind, with EasyMed on the lid */}
    <rect x="344" y="372" width="112" height="74" rx="6" fill="#2B3150" />
    <rect x="336" y="444" width="128" height="8" rx="4" fill="#3A4166" />
    <circle cx="400" cy="409" r="12" fill={TEAL} />
    <rect x="397" y="402" width="6" height="14" rx="1" fill="#FFFFFF" />
    <rect x="393" y="406" width="14" height="6" rx="1" fill="#FFFFFF" />
    <circle cx="400" cy="409" r="12" fill="none" stroke={TEAL} strokeWidth="2" className="interop-motion">
      <animate attributeName="r" values="12;22" dur="2.4s" repeatCount="indefinite" />
      <animate attributeName="opacity" values="0.7;0" dur="2.4s" repeatCount="indefinite" />
    </circle>

    {/* hands */}
    <circle cx="352" cy="440" r="8" fill="#F3C9A6" />
    <circle cx="448" cy="440" r="8" fill="#F3C9A6" />
  </g>
);

const InteropIllustration = ({ className = "" }) => (
  <svg
    viewBox="0 0 800 680"
    className={className}
    role="img"
    aria-label="A clinician using EasyMed while patient data flows from a bedside monitor to the doctor's desk, laboratory, pharmacy and billing"
  >
    <defs>
      <filter id="interop-glow" x="-100%" y="-100%" width="300%" height="300%">
        <feGaussianBlur stdDeviation="3" result="blur" />
        <feMerge>
          <feMergeNode in="blur" />
          <feMergeNode in="SourceGraphic" />
        </feMerge>
      </filter>
      <filter id="interop-shadow" x="-50%" y="-50%" width="200%" height="200%">
        <feDropShadow dx="0" dy="6" stdDeviation="8" floodColor={NAVY} floodOpacity="0.18" />
      </filter>
    </defs>

    {/* backdrop */}
    <circle cx="400" cy="390" r="236" fill="#FFFFFF" opacity="0.65" />
    <circle cx="400" cy="390" r="236" fill="none" stroke="#E3E7F0" strokeWidth="2" />
    <circle cx="400" cy="390" r="290" fill="none" stroke="#ECEFF5" strokeWidth="1.5" strokeDasharray="4 8" />
    <ellipse cx="400" cy="560" rx="200" ry="14" fill="#E3E6EF" />

    {/* data lines: a faint track, a moving dash, and a pulse riding along it */}
    {FLOWS.map((flow) => (
      <g key={flow.id}>
        <path id={flow.id} d={flow.d} fill="none" stroke="#D6DEEA" strokeWidth="3" strokeLinecap="round" />
        <path d={flow.d} fill="none" stroke={TEAL} strokeWidth="2.5" strokeLinecap="round" className="interop-flow" />
        <g className="interop-motion">
          <circle r="5" fill={TEAL} filter="url(#interop-glow)">
            <animateMotion dur="2.6s" begin={flow.begin} repeatCount="indefinite" rotate="auto">
              <mpath href={`#${flow.id}`} />
            </animateMotion>
          </circle>
        </g>
      </g>
    ))}

    {PORTS.map(([cx, cy]) => (
      <g key={`${cx}-${cy}`}>
        <circle cx={cx} cy={cy} r="4.5" fill={TEAL} />
        <circle cx={cx} cy={cy} r="4.5" fill="none" stroke={TEAL} strokeWidth="2" className="interop-motion">
          <animate attributeName="r" values="4.5;13" dur="1.8s" repeatCount="indefinite" />
          <animate attributeName="opacity" values="0.8;0" dur="1.8s" repeatCount="indefinite" />
        </circle>
      </g>
    ))}

    {/* EasyMed hub */}
    <g filter="url(#interop-shadow)">
      <circle cx="400" cy="150" r="34" fill="#FFFFFF" />
    </g>
    <circle cx="400" cy="150" r="34" fill="none" stroke={TEAL} strokeWidth="2" className="interop-motion">
      <animate attributeName="r" values="34;58" dur="2.4s" repeatCount="indefinite" />
      <animate attributeName="opacity" values="0.6;0" dur="2.4s" repeatCount="indefinite" />
    </circle>
    <circle cx="400" cy="150" r="25" fill={NAVY} />
    <rect x="396" y="138" width="8" height="24" rx="2" fill="#FFFFFF" />
    <rect x="388" y="146" width="24" height="8" rx="2" fill="#FFFFFF" />
    <text x="400" y="205" textAnchor="middle" fontSize="13" fontWeight="600" fill={NAVY}>EasyMed</text>

    <Clinician />

    {/* bedside monitor, with a live trace drawn over the card */}
    <Card x={24} y={40} w={190} h={96}>
      <CardTitle icon={FaHeartbeat} title="Patient Monitor" tone="text-warning" />
      <div className="flex items-baseline justify-between mt-1">
        <span className="text-xxs text-gray_dark">Bed 4 · Ward A</span>
        <span className="text-xs font-semibold">78 bpm</span>
      </div>
    </Card>
    <polyline
      points="40,112 70,112 78,104 86,120 94,96 102,124 110,112 140,112 148,106 156,118 164,100 172,122 180,112 198,112"
      fill="none" stroke="#F3D2D2" strokeWidth="2" strokeLinejoin="round"
    />
    <polyline
      points="40,112 70,112 78,104 86,120 94,96 102,124 110,112 140,112 148,106 156,118 164,100 172,122 180,112 198,112"
      fill="none" stroke="#FF3333" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round"
      className="interop-ecg"
    />

    <Card x={586} y={40} w={190} h={96}>
      <CardTitle icon={FaUserMd} title="Doctor's Desk" />
      <div className="text-xxs text-gray_dark mt-1">Vitals received · 2s ago</div>
      <div className="flex gap-1 mt-1">
        <span className="text-xxs rounded px-1.5 py-0.5 bg-light text-primary">BP 120/80</span>
        <span className="text-xxs rounded px-1.5 py-0.5 bg-light text-primary">SpO₂ 98%</span>
      </div>
    </Card>

    <Card x={16} y={300} w={180} h={88}>
      <CardTitle icon={FaFlask} title="Laboratory" />
      <div className="text-xxs text-gray_dark mt-1">CBC · sample collected</div>
      <div className="h-1.5 bg-gray_light rounded mt-1.5">
        <div className="h-1.5 rounded bg-primary_light" style={{ width: "70%" }} />
      </div>
    </Card>

    <Card x={604} y={300} w={180} h={92}>
      <CardTitle icon={FaPills} title="Pharmacy" />
      <div className="text-xxs text-gray_dark mt-1">Amoxicillin 500mg × 15</div>
      <span className="inline-block text-xxs rounded px-1.5 py-0.5 mt-1 bg-success text-white">Dispensed</span>
    </Card>

    <Card x={596} y={536} w={180} h={92}>
      <CardTitle icon={FaFileInvoiceDollar} title="Billing" tone="text-success" />
      <div className="text-xs font-semibold mt-1">KES 4,850</div>
      <div className="text-xxs text-gray_dark">Invoice updated automatically</div>
    </Card>

    {/* a figure for the day, like a dashboard tile */}
    <Card x={30} y={520} w={170} h={104}>
      <div className="text-xs font-semibold">Patients today</div>
      <div className="flex items-end gap-1 h-8 mt-1">
        {[40, 65, 50, 80, 60, 95, 75].map((height, i) => (
          <div key={i} className={`w-2 rounded-sm ${i % 2 ? "bg-primary_light" : "bg-primary"}`} style={{ height: `${height}%` }} />
        ))}
      </div>
      <div className="flex items-baseline gap-2 mt-1">
        <span className="text-base font-semibold">128</span>
        <span className="text-xxs text-success">+12%</span>
      </div>
    </Card>
  </svg>
);

export default InteropIllustration;
