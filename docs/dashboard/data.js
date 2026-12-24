// ============ DATA — origin/main, latest log 2026-12-24 ============

// Two independent dates. LOG_ASOF moves nightly with the trade log;
// ANALYSIS_ASOF only moves when a human rewrites the editorial prose.
// The dashboard shows both, so curated text can never pass as live.
const LOG_ASOF = "2026-12-24";
const ANALYSIS_ASOF = "2026-12-08";

// Equity at each session close. src "broker": data/broker/ (broker 1D equity, cash %
// rebuilt from broker activities; scripts/performance.py). src "log": a TRADE-LOG
// EOD snapshot after the last broker fetch, broker unverified: equity and cash only.
// {d, n: sessions since the phase-start close, v: equity $, cash: cash %, dp: day P&L %
//  from the previous close, src, spy: SPY total return % over the same two closes,
//  spyc: SPY total return % since the phase-start close; adjusted SIP closes in
//  data/broker/. dp, spy, spyc are null for log points: no return without SPY's}
const EQ_BROKER = {through: "2026-12-23", fetched: "2026-12-24"};
const EQ = [
{d:"2026-04-27",n:0,v:100000.00,cash:100.0,dp:0,src:"broker",spy:0.00,spyc:0.00,note:"Day 0 baseline"},
{d:"2026-04-28",n:1,v:100759.69,cash:41.2,dp:0.76,src:"broker",spy:-0.49,spyc:-0.49,note:""},
{d:"2026-04-29",n:2,v:100812.87,cash:41.2,dp:0.05,src:"broker",spy:-0.02,spyc:-0.50,note:""},
{d:"2026-04-30",n:3,v:101181.11,cash:41.0,dp:0.37,src:"broker",spy:1.00,spyc:0.49,note:"AMD leads the book, up on cost"},
{d:"2026-05-01",n:4,v:102159.73,cash:40.6,dp:0.97,src:"broker",spy:0.28,spyc:0.77,note:""},
{d:"2026-05-04",n:5,v:102159.73,cash:40.6,dp:0,src:"broker",spy:-0.37,spyc:0.40,note:""},
{d:"2026-05-05",n:6,v:100498.15,cash:41.3,dp:-1.63,src:"broker",spy:0.80,spyc:1.20,note:""},
{d:"2026-05-06",n:7,v:104336.77,cash:82.1,dp:3.82,src:"broker",spy:1.39,spyc:2.61,note:""},
{d:"2026-05-07",n:8,v:104491.12,cash:23.1,dp:0.15,src:"broker",spy:-0.31,spyc:2.30,note:""},
{d:"2026-05-08",n:9,v:106946.49,cash:22.5,dp:2.35,src:"broker",spy:0.83,spyc:3.14,note:""},
{d:"2026-05-11",n:10,v:108081.57,cash:22.3,dp:1.06,src:"broker",spy:0.23,spyc:3.37,note:""},
{d:"2026-05-12",n:11,v:107685.39,cash:22.4,dp:-0.37,src:"broker",spy:-0.15,spyc:3.22,note:""},
{d:"2026-05-13",n:12,v:107230.38,cash:22.5,dp:-0.42,src:"broker",spy:0.56,spyc:3.80,note:""},
{d:"2026-05-14",n:13,v:109056.84,cash:22.1,dp:1.70,src:"broker",spy:0.79,spyc:4.61,note:""},
{d:"2026-05-15",n:14,v:107623.76,cash:22.4,dp:-1.31,src:"broker",spy:-1.20,spyc:3.36,note:""},
{d:"2026-05-18",n:15,v:107757.96,cash:41.5,dp:0.12,src:"broker",spy:-0.07,spyc:3.28,note:""},
{d:"2026-05-19",n:16,v:107910.70,cash:41.5,dp:0.14,src:"broker",spy:-0.67,spyc:2.60,note:""},
{d:"2026-05-20",n:17,v:107577.58,cash:41.6,dp:-0.31,src:"broker",spy:1.03,spyc:3.65,note:""},
{d:"2026-05-21",n:18,v:107111.40,cash:41.8,dp:-0.43,src:"broker",spy:0.20,spyc:3.85,note:""},
{d:"2026-05-22",n:19,v:106602.08,cash:42.0,dp:-0.48,src:"broker",spy:0.39,spyc:4.26,note:""},
{d:"2026-05-26",n:20,v:106665.80,cash:39.9,dp:0.06,src:"broker",spy:0.66,spyc:4.95,note:""},
{d:"2026-05-27",n:21,v:106166.74,cash:43.3,dp:-0.47,src:"broker",spy:-0.02,spyc:4.93,note:"MU up on cost · XOM round trip closed (blotter)"},
{d:"2026-05-28",n:22,v:107879.45,cash:42.6,dp:1.61,src:"broker",spy:0.55,spyc:5.51,note:""},
{d:"2026-05-29",n:23,v:111880.45,cash:41.1,dp:3.71,src:"broker",spy:0.25,spyc:5.78,note:""},
{d:"2026-06-01",n:24,v:114645.67,cash:40.1,dp:2.47,src:"broker",spy:0.27,spyc:6.07,note:""},
{d:"2026-06-02",n:25,v:113362.76,cash:60.9,dp:-1.12,src:"broker",spy:0.14,spyc:6.21,note:""},
{d:"2026-06-03",n:26,v:114369.86,cash:24.8,dp:0.89,src:"broker",spy:-0.70,spyc:5.46,note:""},
{d:"2026-06-04",n:27,v:110334.96,cash:63.5,dp:-3.53,src:"broker",spy:0.38,spyc:5.86,note:"MU and AVGO sold — 36% deployed"},
{d:"2026-06-05",n:28,v:108568.32,cash:64.6,dp:-1.60,src:"broker",spy:-2.58,spyc:3.13,note:""},
{d:"2026-06-08",n:29,v:108650.28,cash:64.5,dp:0.08,src:"broker",spy:0.23,spyc:3.36,note:""},
{d:"2026-06-09",n:30,v:107304.74,cash:100.0,dp:-1.24,src:"broker",spy:-0.29,spyc:3.06,note:"MSFT & NVDA stops fired — full reset"},
{d:"2026-06-10",n:31,v:107372.89,cash:80.1,dp:0.06,src:"broker",spy:-1.58,spyc:1.44,note:"Redeployed into XOM"},
{d:"2026-06-11",n:32,v:106802.05,cash:80.5,dp:-0.53,src:"broker",spy:1.70,spyc:3.16,note:""},
{d:"2026-06-12",n:33,v:106860.27,cash:80.5,dp:0.05,src:"broker",spy:0.54,spyc:3.72,note:"First weekly review written"},
{d:"2026-06-15",n:34,v:106111.89,cash:100.0,dp:-0.70,src:"broker",spy:1.76,spyc:5.55,note:""},
{d:"2026-06-16",n:35,v:106111.89,cash:100.0,dp:0,src:"broker",spy:-0.60,spyc:4.92,note:""},
{d:"2026-06-17",n:36,v:106111.89,cash:100.0,dp:0,src:"broker",spy:-1.25,spyc:3.61,note:"100% cash — FOMC hold"},
{d:"2026-06-18",n:37,v:106111.89,cash:100.0,dp:0,src:"broker",spy:1.04,spyc:4.68,note:"100% cash"},
{d:"2026-06-22",n:38,v:106111.89,cash:100.0,dp:0,src:"broker",spy:-0.32,spyc:4.35,note:"/conviction run: DELL ✓ GNRC ✓ MU refused"},
{d:"2026-06-23",n:39,v:106111.89,cash:100.0,dp:0,src:"broker",spy:-1.45,spyc:2.84,note:"100% cash"},
{d:"2026-06-24",n:40,v:106111.89,cash:100.0,dp:0,src:"broker",spy:-0.05,spyc:2.79,note:"100% cash — 6th straight idle session"},
{d:"2026-06-25",n:41,v:106366.53,cash:60.4,dp:0.24,src:"broker",spy:0.14,spyc:2.94,note:"Idle streak broken: GOOGL + XLF bought"},
{d:"2026-06-26",n:42,v:106021.49,cash:60.6,dp:-0.32,src:"broker",spy:-0.72,spyc:2.20,note:""},
{d:"2026-06-29",n:43,v:107031.48,cash:40.2,dp:0.95,src:"broker",spy:1.65,spyc:3.88,note:"XLF→XLI/XLB sector rotation"},
{d:"2026-06-30",n:44,v:107446.17,cash:20.6,dp:0.39,src:"broker",spy:0.78,spyc:4.69,note:"XLP added — INSIDE 75–85% band for the first time"},
{d:"2026-07-01",n:45,v:107603.11,cash:20.5,dp:0.15,src:"broker",spy:-0.13,spyc:4.55,note:""},
{d:"2026-07-02",n:46,v:108416.69,cash:20.4,dp:0.76,src:"broker",spy:-0.13,spyc:4.41,note:"Review Jul 3, broker records (data/broker/) Jun 25 close → Jul 2 close: bot +1.93% vs SPY +1.43% over 5 sessions; 13 closed trades in 46 sessions by then (under 30): no edge claim"},
{d:"2026-07-06",n:47,v:108779.33,cash:20.3,dp:0.33,src:"broker",spy:0.87,spyc:5.32,note:"Post-reset high"},
{d:"2026-07-07",n:48,v:108442.15,cash:20.4,dp:-0.31,src:"broker",spy:-0.48,spyc:4.82,note:""},
{d:"2026-07-08",n:49,v:107224.27,cash:20.6,dp:-1.12,src:"broker",spy:-0.31,spyc:4.50,note:""},
{d:"2026-07-09",n:50,v:106860.15,cash:20.7,dp:-0.34,src:"broker",spy:0.85,spyc:5.38,note:""},
{d:"2026-07-10",n:51,v:107337.65,cash:20.6,dp:0.45,src:"broker",spy:0.43,spyc:5.83,note:""},
{d:"2026-07-13",n:52,v:106858.09,cash:20.7,dp:-0.45,src:"broker",spy:-0.76,spyc:5.03,note:""},
{d:"2026-07-14",n:53,v:107033.59,cash:20.6,dp:0.16,src:"broker",spy:0.35,spyc:5.40,note:""},
{d:"2026-07-15",n:54,v:107650.59,cash:20.5,dp:0.58,src:"broker",spy:0.40,spyc:5.81,note:"GOOGL at its intraweek high"},
{d:"2026-07-16",n:55,v:107386.19,cash:20.6,dp:-0.25,src:"broker",spy:-0.54,spyc:5.24,note:""},
{d:"2026-07-17",n:56,v:106520.25,cash:20.7,dp:-0.81,src:"broker",spy:-0.99,spyc:4.20,note:""},
{d:"2026-07-20",n:57,v:106405.75,cash:20.8,dp:-0.11,src:"broker",spy:-0.16,spyc:4.03,note:""},
{d:"2026-07-21",n:58,v:105997.15,cash:20.8,dp:-0.38,src:"broker",spy:0.83,spyc:4.90,note:""},
{d:"2026-07-22",n:59,v:106082.11,cash:20.8,dp:0.08,src:"broker",spy:-0.12,spyc:4.78,note:"GOOGL 0.7% above its stop into Q2 print"},
{d:"2026-07-23",n:60,v:104741.67,cash:40.2,dp:-1.26,src:"broker",spy:-1.24,spyc:3.48,note:"GOOGL gapped through its stop (round trip in the blotter)"},
{d:"2026-07-24",n:61,v:105454.83,cash:39.9,dp:0.68,src:"broker",spy:0.10,spyc:3.59,note:"Weekly review: source a single-name engine"},
{d:"2026-07-27",n:62,v:105878.53,cash:39.8,dp:0.40,src:"broker",spy:0.02,spyc:3.61,note:"All 3 positions green on cost"},
{d:"2026-07-28",n:63,v:106612.57,cash:39.5,dp:0.69,src:"broker",spy:0.24,spyc:3.86,note:""},
{d:"2026-07-29",n:64,v:106612.57,cash:39.5,dp:0,src:"broker",spy:-1.54,spyc:2.26,note:""},
{d:"2026-07-30",n:65,v:105451.07,cash:39.9,dp:-1.09,src:"broker",spy:1.68,spyc:3.98,note:""},
{d:"2026-07-31",n:66,v:105015.75,cash:40.1,dp:-0.41,src:"broker",spy:0.72,spyc:4.72,note:""},
{d:"2026-08-03",n:67,v:105592.33,cash:39.9,dp:0.55,src:"broker",spy:1.42,spyc:6.22,note:""},
{d:"2026-08-04",n:68,v:106503.55,cash:39.5,dp:0.86,src:"broker",spy:1.80,spyc:8.13,note:"Still all 3 green on cost"},
{d:"2026-08-05",n:69,v:106751.43,cash:39.5,dp:0.23,src:"broker",spy:-0.20,spyc:7.92,note:""},
{d:"2026-08-06",n:70,v:106318.35,cash:39.6,dp:-0.41,src:"broker",spy:-0.16,spyc:7.74,note:""},
{d:"2026-08-07",n:71,v:106653.85,cash:39.5,dp:0.32,src:"broker",spy:0.61,spyc:8.40,note:"Rule 12 written: deployment backstop after 3 idle sessions"},
{d:"2026-08-10",n:72,v:106504.54,cash:19.8,dp:-0.14,src:"broker",spy:-0.03,spyc:8.37,note:"Rule 12 fires: XLK bought — 60.4% → 80.2%, back in band"},
{d:"2026-08-11",n:73,v:106565.99,cash:19.8,dp:0.06,src:"broker",spy:-0.32,spyc:8.02,note:""},
{d:"2026-08-12",n:74,v:106722.69,cash:19.7,dp:0.15,src:"broker",spy:0.25,spyc:8.29,note:""},
{d:"2026-08-13",n:75,v:107044.93,cash:19.7,dp:0.30,src:"broker",spy:0.70,spyc:9.05,note:""},
{d:"2026-08-14",n:76,v:107160.59,cash:19.7,dp:0.11,src:"broker",spy:-0.20,spyc:8.83,note:""},
{d:"2026-08-17",n:77,v:106697.17,cash:19.8,dp:-0.43,src:"broker",spy:-0.47,spyc:8.32,note:""},
{d:"2026-08-18",n:78,v:105887.25,cash:19.9,dp:-0.76,src:"broker",spy:-0.68,spyc:7.59,note:""},
{d:"2026-08-19",n:79,v:106022.45,cash:19.9,dp:0.13,src:"broker",spy:0.21,spyc:7.81,note:""},
{d:"2026-08-20",n:80,v:105362.89,cash:20.0,dp:-0.62,src:"broker",spy:-0.84,spyc:6.91,note:""},
{d:"2026-08-21",n:81,v:106071.03,cash:19.9,dp:0.67,src:"broker",spy:0.41,spyc:7.34,note:""},
{d:"2026-08-24",n:82,v:105942.39,cash:19.9,dp:-0.12,src:"broker",spy:-0.29,spyc:7.03,note:""},
{d:"2026-08-25",n:83,v:105829.57,cash:19.9,dp:-0.11,src:"broker",spy:0.32,spyc:7.37,note:""},
{d:"2026-08-26",n:84,v:106152.39,cash:19.9,dp:0.31,src:"broker",spy:0.02,spyc:7.40,note:""},
{d:"2026-08-27",n:85,v:106141.21,cash:19.9,dp:-0.01,src:"broker",spy:0.66,spyc:8.10,note:""},
{d:"2026-08-28",n:86,v:105693.51,cash:19.9,dp:-0.42,src:"broker",spy:-0.23,spyc:7.85,note:""},
{d:"2026-08-31",n:87,v:105231.69,cash:20.0,dp:-0.44,src:"broker",spy:-0.30,spyc:7.53,note:""},
{d:"2026-09-01",n:88,v:104445.03,cash:20.2,dp:-0.75,src:"broker",spy:-0.69,spyc:6.79,note:""},
{d:"2026-09-02",n:89,v:104878.91,cash:20.1,dp:0.42,src:"broker",spy:0.44,spyc:7.27,note:""},
{d:"2026-09-03",n:90,v:105147.37,cash:20.0,dp:0.26,src:"broker",spy:1.05,spyc:8.39,note:""},
{d:"2026-09-04",n:91,v:105132.29,cash:20.0,dp:-0.01,src:"broker",spy:-0.39,spyc:7.97,note:""},
{d:"2026-09-08",n:92,v:104753.77,cash:20.1,dp:-0.36,src:"broker",spy:-0.55,spyc:7.38,note:""},
{d:"2026-09-09",n:93,v:103979.59,cash:20.3,dp:-0.74,src:"broker",spy:-0.46,spyc:6.88,note:""},
{d:"2026-09-10",n:94,v:103289.39,cash:20.4,dp:-0.66,src:"broker",spy:-0.60,spyc:6.24,note:""},
{d:"2026-09-11",n:95,v:103925.69,cash:20.3,dp:0.62,src:"broker",spy:0.85,spyc:7.14,note:""},
{d:"2026-09-14",n:96,v:103176.77,cash:39.4,dp:-0.72,src:"broker",spy:-0.45,spyc:6.67,note:"XLI stop fires after 77 days (blotter)"},
{d:"2026-09-15",n:97,v:103042.67,cash:39.4,dp:-0.13,src:"broker",spy:-0.46,spyc:6.18,note:""},
{d:"2026-09-16",n:98,v:102811.51,cash:39.5,dp:-0.22,src:"broker",spy:-0.44,spyc:5.71,note:""},
{d:"2026-09-17",n:99,v:103631.88,cash:20.0,dp:0.80,src:"broker",spy:1.13,spyc:6.91,note:"XLE bought — energy sleeve opened"},
{d:"2026-09-18",n:100,v:103282.35,cash:20.1,dp:-0.34,src:"broker",spy:0.13,spyc:7.05,note:""},
{d:"2026-09-21",n:101,v:102959.64,cash:20.2,dp:-0.31,src:"broker",spy:1.55,spyc:8.70,note:""},
{d:"2026-09-22",n:102,v:103447.54,cash:20.1,dp:0.47,src:"broker",spy:-0.02,spyc:8.69,note:""},
{d:"2026-09-23",n:103,v:103348.87,cash:20.1,dp:-0.10,src:"broker",spy:-0.72,spyc:7.91,note:""},
{d:"2026-09-24",n:104,v:102920.14,cash:20.2,dp:-0.41,src:"broker",spy:-0.08,spyc:7.82,note:""},
{d:"2026-09-25",n:105,v:103060.14,cash:20.1,dp:0.14,src:"broker",spy:0.54,spyc:8.40,note:""},
{d:"2026-09-28",n:106,v:102713.39,cash:15.2,dp:-0.34,src:"broker",spy:-0.74,spyc:7.60,note:"MPC bought — first single name since GOOGL (rule 14)"},
{d:"2026-09-29",n:107,v:102309.60,cash:15.2,dp:-0.39,src:"broker",spy:-0.18,spyc:7.40,note:""},
{d:"2026-09-30",n:108,v:102032.28,cash:35.0,dp:-0.27,src:"broker",spy:-0.21,spyc:7.18,note:"XLB stop fires after 93 days (blotter)"},
{d:"2026-10-01",n:109,v:102890.19,cash:34.7,dp:0.84,src:"broker",spy:0.18,spyc:7.37,note:""},
{d:"2026-10-02",n:110,v:103251.50,cash:20.0,dp:0.35,src:"broker",spy:0.74,spyc:8.16,note:"PSX bought — second refiner"},
{d:"2026-10-05",n:111,v:104138.17,cash:19.8,dp:0.86,src:"broker",spy:0.67,spyc:8.89,note:""},
{d:"2026-10-06",n:112,v:104530.87,cash:19.7,dp:0.38,src:"broker",spy:0.55,spyc:9.49,note:""},
{d:"2026-10-07",n:113,v:104549.27,cash:19.7,dp:0.02,src:"broker",spy:-0.24,spyc:9.23,note:""},
{d:"2026-10-08",n:114,v:106002.53,cash:19.5,dp:1.39,src:"broker",spy:-0.42,spyc:8.77,note:""},
{d:"2026-10-09",n:115,v:105764.30,cash:19.5,dp:-0.22,src:"broker",spy:0.60,spyc:9.42,note:""},
{d:"2026-10-12",n:116,v:106264.16,cash:19.4,dp:0.47,src:"broker",spy:-0.06,spyc:9.35,note:""},
{d:"2026-10-13",n:117,v:107448.32,cash:19.2,dp:1.11,src:"broker",spy:-0.01,spyc:9.34,note:"STRATEGY_VERSION unset: market-open halts at the version gate"},
{d:"2026-10-14",n:118,v:107757.49,cash:19.1,dp:0.29,src:"broker",spy:-1.08,spyc:8.16,note:""},
{d:"2026-10-15",n:119,v:106875.71,cash:19.3,dp:-0.82,src:"broker",spy:0.28,spyc:8.46,note:""},
{d:"2026-10-16",n:120,v:107169.51,cash:38.4,dp:0.27,src:"broker",spy:-1.11,spyc:7.26,note:""},
{d:"2026-10-19",n:121,v:106268.60,cash:20.3,dp:-0.84,src:"broker",spy:0.42,spyc:7.72,note:""},
{d:"2026-10-20",n:122,v:106034.22,cash:26.1,dp:-0.22,src:"broker",spy:0.34,spyc:8.08,note:""},
{d:"2026-10-21",n:123,v:106625.98,cash:26.0,dp:0.56,src:"broker",spy:0.53,spyc:8.65,note:""},
{d:"2026-10-22",n:124,v:104734.03,cash:33.3,dp:-1.77,src:"broker",spy:-1.18,spyc:7.36,note:""},
{d:"2026-10-23",n:125,v:105550.89,cash:19.9,dp:0.78,src:"broker",spy:-0.52,spyc:6.80,note:""},
{d:"2026-10-26",n:126,v:106067.08,cash:19.8,dp:0.49,src:"broker",spy:0.71,spyc:7.56,note:""},
{d:"2026-10-27",n:127,v:104697.28,cash:34.7,dp:-1.29,src:"broker",spy:0.56,spyc:8.16,note:""},
{d:"2026-10-28",n:128,v:104769.96,cash:34.7,dp:0.07,src:"broker",spy:0.34,spyc:8.54,note:""},
{d:"2026-10-29",n:129,v:105277.89,cash:34.5,dp:0.48,src:"broker",spy:-0.38,spyc:8.12,note:""},
{d:"2026-10-30",n:130,v:105793.21,cash:34.3,dp:0.49,src:"broker",spy:-1.77,spyc:6.21,note:""},
{d:"2026-11-02",n:131,v:104772.97,cash:21.3,dp:-0.96,src:"broker",spy:-0.48,spyc:5.70,note:""},
{d:"2026-11-03",n:132,v:104295.09,cash:21.4,dp:-0.46,src:"broker",spy:0.30,spyc:6.01,note:""},
{d:"2026-11-04",n:133,v:103983.63,cash:40.3,dp:-0.30,src:"broker",spy:1.65,spyc:7.76,note:""},
{d:"2026-11-05",n:134,v:101834.62,cash:24.9,dp:-2.07,src:"broker",spy:-4.41,spyc:3.01,note:""},
{d:"2026-11-06",n:135,v:101756.58,cash:24.9,dp:-0.08,src:"broker",spy:0.31,spyc:3.33,note:""},
{d:"2026-11-09",n:136,v:103292.35,cash:24.5,dp:1.51,src:"broker",spy:2.37,spyc:5.78,note:""},
{d:"2026-11-10",n:137,v:102949.40,cash:37.7,dp:-0.33,src:"broker",spy:-0.37,spyc:5.39,note:""},
{d:"2026-11-11",n:138,v:103001.35,cash:37.7,dp:0.05,src:"broker",spy:1.32,spyc:6.78,note:""},
{d:"2026-11-12",n:139,v:102504.40,cash:37.9,dp:-0.48,src:"broker",spy:-0.35,spyc:6.40,note:""},
{d:"2026-11-13",n:140,v:103216.12,cash:20.0,dp:0.69,src:"broker",spy:-0.36,spyc:6.02,note:""},
{d:"2026-11-16",n:141,v:102709.73,cash:20.1,dp:-0.49,src:"broker",spy:-1.91,spyc:3.99,note:""},
{d:"2026-11-17",n:142,v:101948.26,cash:20.2,dp:-0.74,src:"broker",spy:-1.02,spyc:2.93,note:""},
{d:"2026-11-18",n:143,v:101210.40,cash:35.6,dp:-0.72,src:"broker",spy:-0.31,spyc:2.62,note:""},
{d:"2026-11-19",n:144,v:99725.13,cash:16.5,dp:-1.47,src:"broker",spy:-1.96,spyc:0.60,note:""},
{d:"2026-11-20",n:145,v:98990.00,cash:25.5,dp:-0.74,src:"broker",spy:-3.64,spyc:-3.06,note:""},
{d:"2026-11-23",n:146,v:99839.99,cash:25.3,dp:0.86,src:"broker",spy:4.71,spyc:1.51,note:""},
{d:"2026-11-24",n:147,v:101260.27,cash:16.0,dp:1.42,src:"broker",spy:-0.49,spyc:1.01,note:""},
{d:"2026-11-25",n:148,v:101062.16,cash:16.0,dp:-0.20,src:"broker",spy:-0.29,spyc:0.72,note:""},
{d:"2026-11-27",n:149,v:101479.03,cash:15.9,dp:0.41,src:"broker",spy:1.62,spyc:2.35,note:""},
{d:"2026-11-30",n:150,v:100668.93,cash:16.1,dp:-0.80,src:"broker",spy:0.63,spyc:3.00,note:""},
{d:"2026-12-01",n:151,v:99798.49,cash:16.2,dp:-0.86,src:"broker",spy:0.84,spyc:3.86,note:""},
{d:"2026-12-02",n:152,v:100794.26,cash:16.1,dp:1.00,src:"broker",spy:-0.03,spyc:3.84,note:""},
{d:"2026-12-03",n:153,v:100277.21,cash:16.1,dp:-0.51,src:"broker",spy:0.04,spyc:3.88,note:""},
{d:"2026-12-04",n:154,v:101078.12,cash:16.0,dp:0.80,src:"broker",spy:-1.50,spyc:2.32,note:""},
{d:"2026-12-07",n:155,v:100885.20,cash:16.0,dp:-0.19,src:"broker",spy:-0.95,spyc:1.35,note:""},
{d:"2026-12-08",n:156,v:100682.92,cash:16.1,dp:-0.20,src:"broker",spy:0.45,spyc:1.80,note:""},
{d:"2026-12-09",n:157,v:100064.70,cash:16.2,dp:-0.61,src:"broker",spy:0.05,spyc:1.85,note:""},
{d:"2026-12-10",n:158,v:98417.40,cash:16.4,dp:-1.65,src:"broker",spy:-2.93,spyc:-1.13,note:""},
{d:"2026-12-11",n:159,v:98041.05,cash:16.5,dp:-0.38,src:"broker",spy:0.26,spyc:-0.88,note:""},
{d:"2026-12-14",n:160,v:97466.49,cash:25.7,dp:-0.59,src:"broker",spy:-1.12,spyc:-1.99,note:""},
{d:"2026-12-15",n:161,v:96262.89,cash:16.1,dp:-1.23,src:"broker",spy:-1.27,spyc:-3.23,note:""},
{d:"2026-12-16",n:162,v:95818.11,cash:58.2,dp:-0.46,src:"broker",spy:1.10,spyc:-2.17,note:""},
{d:"2026-12-17",n:163,v:96195.03,cash:58.0,dp:0.39,src:"broker",spy:3.30,spyc:1.06,note:""},
{d:"2026-12-18",n:164,v:97502.94,cash:37.7,dp:1.36,src:"broker",spy:1.48,spyc:2.56,note:""},
{d:"2026-12-21",n:165,v:97209.49,cash:20.2,dp:-0.30,src:"broker",spy:0.56,spyc:3.13,note:""},
{d:"2026-12-22",n:166,v:96270.62,cash:20.4,dp:-0.97,src:"broker",spy:-0.38,spyc:2.74,note:""},
{d:"2026-12-23",n:167,v:97739.19,cash:20.1,dp:1.53,src:"broker",spy:0.79,spyc:3.55,note:""},
{d:"2026-12-24",n:168,v:97935.76,cash:20.0,dp:null,src:"log",spy:null,spyc:null,note:""}
];

// Phase figures for the broker-recorded window (scripts/performance.py), each
// with SPY's total return over the same closes. Percent. trips/sessions and
// peakTrips/peakSes: closed round trips and sessions behind each figure; edgeN:
// closed trades below which no outperformance is evidence of edge.
const PERF = {start:"2026-04-27", end:"2026-12-23", bot:-2.26, spy:3.55, dd:-16.42, ddPk:"2026-06-01", ddTr:"2026-12-16", spyDd:-11.62, spyDdPk:"2026-10-06", spyDdTr:"2026-12-15", peakOn:"2026-06-01", peak:114645.67, peakRet:14.65, peakSpy:6.06, peakTrips:6, peakSes:24, trips:28, sessions:167, edgeN:30};

// Weekly reviews, labelled by review date. start, end, bb, spy: the review window
// (scripts/performance.py review_window: the close before the previous review date
// to the close before this one) and the bot's and SPY's total return % over it,
// from data/broker/, the figures `performance.py --week` logs; null past the
// records. rel: bb − spy in pp from the unrounded returns; ses: sessions in the
// window; trips, tses: closed round trips and sessions by `end`. Nothing is taken
// from the review's own stats table (memory/WEEKLY-REVIEW.md keeps those).
const WEEKS = [
{w:"05/01", start:"2026-04-27", end:"2026-04-30", bb:1.18, spy:0.49, trips:0, rel:0.69, ses:3, tses:3},
{w:"05/08", start:"2026-04-30", end:"2026-05-07", bb:3.27, spy:1.80, trips:2, rel:1.47, ses:5, tses:8},
{w:"05/15", start:"2026-05-07", end:"2026-05-14", bb:4.37, spy:2.27, trips:2, rel:2.10, ses:5, tses:13},
{w:"05/22", start:"2026-05-14", end:"2026-05-21", bb:-1.78, spy:-0.73, trips:4, rel:-1.06, ses:5, tses:18},
{w:"05/29", start:"2026-05-21", end:"2026-05-28", bb:0.72, spy:1.60, trips:6, rel:-0.88, ses:4, tses:22},
{w:"06/05", start:"2026-05-28", end:"2026-06-04", bb:2.28, spy:0.33, trips:9, rel:1.95, ses:5, tses:27},
{w:"06/12", start:"2026-06-04", end:"2026-06-11", bb:-3.20, spy:-2.55, trips:11, rel:-0.65, ses:5, tses:32},
{w:"06/19", start:"2026-06-11", end:"2026-06-18", bb:-0.65, spy:1.48, trips:12, rel:-2.12, ses:5, tses:37},
{w:"06/26", start:"2026-06-18", end:"2026-06-25", bb:0.24, spy:-1.67, trips:12, rel:1.91, ses:4, tses:41},
{w:"07/03", start:"2026-06-25", end:"2026-07-02", bb:1.93, spy:1.43, trips:13, rel:0.50, ses:5, tses:46},
{w:"07/10", start:"2026-07-02", end:"2026-07-09", bb:-1.44, spy:0.93, trips:13, rel:-2.37, ses:4, tses:50},
{w:"07/17", start:"2026-07-09", end:"2026-07-16", bb:0.49, spy:-0.13, trips:13, rel:0.62, ses:5, tses:55},
{w:"07/24", start:"2026-07-16", end:"2026-07-23", bb:-2.46, spy:-1.67, trips:14, rel:-0.79, ses:5, tses:60},
{w:"07/31", start:"2026-07-23", end:"2026-07-30", bb:0.68, spy:0.48, trips:14, rel:0.20, ses:5, tses:65},
{w:"08/07", start:"2026-07-30", end:"2026-08-06", bb:0.82, spy:3.62, trips:14, rel:-2.80, ses:5, tses:70},
{w:"08/14", start:"2026-08-06", end:"2026-08-13", bb:0.68, spy:1.21, trips:14, rel:-0.53, ses:5, tses:75},
{w:"08/21", start:"2026-08-13", end:"2026-08-20", bb:-1.57, spy:-1.96, trips:14, rel:0.39, ses:5, tses:80},
{w:"08/28", start:"2026-08-20", end:"2026-08-27", bb:0.74, spy:1.11, trips:14, rel:-0.38, ses:5, tses:85},
{w:"09/04", start:"2026-08-27", end:"2026-09-03", bb:-0.94, spy:0.27, trips:14, rel:-1.20, ses:5, tses:90},
{w:"09/11", start:"2026-09-03", end:"2026-09-10", bb:-1.77, spy:-1.98, trips:14, rel:0.22, ses:4, tses:94},
{w:"09/18", start:"2026-09-10", end:"2026-09-17", bb:0.33, spy:0.63, trips:15, rel:-0.30, ses:5, tses:99},
{w:"09/25", start:"2026-09-17", end:"2026-09-24", bb:-0.69, spy:0.85, trips:15, rel:-1.54, ses:5, tses:104},
{w:"10/02", start:"2026-09-24", end:"2026-10-01", bb:-0.03, spy:-0.42, trips:16, rel:0.39, ses:5, tses:109},
{w:"10/09", start:"2026-10-01", end:"2026-10-08", bb:3.02, spy:1.30, trips:16, rel:1.72, ses:5, tses:114},
{w:"10/16", start:"2026-10-08", end:"2026-10-15", bb:0.82, spy:-0.28, trips:16, rel:1.10, ses:5, tses:119},
{w:"10/23", start:"2026-10-15", end:"2026-10-22", bb:-2.00, spy:-1.01, trips:19, rel:-0.99, ses:5, tses:124},
{w:"10/30", start:"2026-10-22", end:"2026-10-29", bb:0.52, spy:0.71, trips:20, rel:-0.19, ses:5, tses:129},
{w:"11/06", start:"2026-10-29", end:"2026-11-05", bb:-3.27, spy:-4.73, trips:21, rel:1.46, ses:5, tses:134},
{w:"11/13", start:"2026-11-05", end:"2026-11-12", bb:0.66, spy:3.29, trips:22, rel:-2.63, ses:5, tses:139},
{w:"11/20", start:"2026-11-12", end:"2026-11-19", bb:-2.71, spy:-5.45, trips:23, rel:2.74, ses:5, tses:144},
{w:"11/27", start:"2026-11-19", end:"2026-11-25", bb:1.34, spy:0.12, trips:24, rel:1.22, ses:4, tses:148},
{w:"12/04", start:"2026-11-25", end:"2026-12-03", bb:-0.78, spy:3.14, trips:24, rel:-3.91, ses:5, tses:153},
{w:"12/11", start:"2026-12-03", end:"2026-12-10", bb:-1.85, spy:-4.83, trips:24, rel:2.97, ses:5, tses:158},
{w:"12/18", start:"2026-12-10", end:"2026-12-17", bb:-2.26, spy:2.22, trips:28, rel:-4.48, ses:5, tses:163}
];

const BOOK = [ // Dec 24 EOD
{s:"AVGO", q:43, in:399.03, c:396.13, pl:45.87, plp:0.27, spy:0.27, hold:"2026-12-21 14:35 UTC → 2026-12-23", stop:360.90, protection:"fixed", w:17.4},
{s:"DUK", q:70, in:129.55, c:129.14, pl:-137.20, plp:-1.51, spy:3.33, hold:"2026-11-24 14:32 UTC → 2026-12-23", stop:119.81, protection:"trailing", w:9.2},
{s:"NVDA", q:140, in:135.89, c:140.75, pl:690.40, plp:3.63, spy:2.70, hold:"2026-12-18 14:34 UTC → 2026-12-23", stop:131.337, protection:"trailing", w:20.1},
{s:"XLP", q:250, in:83.76, c:89.11, pl:1170.00, plp:5.59, spy:-0.34, hold:"2026-06-30 13:34 UTC → 2026-12-23", stop:84.375, protection:"trailing", w:22.7},
{s:"XOM", q:64, in:149.79, c:160.16, pl:589.95, plp:6.15, spy:5.20, hold:"2026-12-15 14:38 UTC → 2026-12-23", stop:144.21, protection:"trailing", w:10.5}
];

// Run records (ADR 0012), from state/events.jsonl: machine-written by every
// routine and protection-monitor run, reconciled, never curated. Runs started
// before LOG_ASOF only. Runs before `since` (or all runs, while it is null)
// are unprovenanced: no record of code, rulebook, prompt or model exists and
// none is backfilled.
const RUNS = {"outcomes": {"actions": 21, "incident": 33, "no-trade": 192, "refused": 45, "unfinished": 1}, "recent": [{"dirty": false, "e": "2026-12-23T23:50:21+00:00", "m": "not-applicable", "n": {"a": 0, "i": 0, "in": 0, "r": 1}, "o": "refused", "r": "protection-monitor", "rb": "v1.3", "run": "protection-monitor-20261223T235018Z-2994b2", "s": "2026-12-23T23:50:18+00:00", "sha": "e8779ab", "t": "schedule"}, {"dirty": false, "e": "2026-12-23T21:10:16+00:00", "m": "claude-opus-5-5", "n": {"a": 0, "i": 0, "in": 0, "r": 0}, "o": "no-trade", "r": "daily-summary", "rb": "v1.3", "run": "daily-summary-20261223T210930Z-d14939", "s": "2026-12-23T21:09:30+00:00", "sha": "24d73ba", "t": "cloud"}, {"dirty": false, "e": "2026-12-23T19:29:46+00:00", "m": "not-applicable", "n": {"a": 0, "i": 0, "in": 0, "r": 1}, "o": "refused", "r": "protection-monitor", "rb": "v1.3", "run": "protection-monitor-20261223T192944Z-2db083", "s": "2026-12-23T19:29:44+00:00", "sha": "5c0cdee", "t": "schedule"}, {"dirty": false, "e": "2026-12-23T17:04:45+00:00", "m": "claude-opus-5-5", "n": {"a": 0, "i": 0, "in": 0, "r": 0}, "o": "no-trade", "r": "midday", "rb": "v1.3", "run": "midday-20261223T170402Z-c2abc6", "s": "2026-12-23T17:04:02+00:00", "sha": "cb78a79", "t": "cloud"}, {"dirty": false, "e": "2026-12-23T14:33:54+00:00", "m": "claude-opus-5-5", "n": {"a": 0, "i": 0, "in": 0, "r": 0}, "o": "no-trade", "r": "market-open", "rb": "v1.3", "run": "market-open-20261223T143319Z-1515e2", "s": "2026-12-23T14:33:19+00:00", "sha": "a95f935", "t": "cloud"}, {"dirty": false, "e": "2026-12-23T11:33:53+00:00", "m": "claude-opus-5-5", "n": {"a": 0, "i": 0, "in": 0, "r": 0}, "o": "no-trade", "r": "pre-market", "rb": "v1.3", "run": "pre-market-20261223T113239Z-0a4231", "s": "2026-12-23T11:32:39+00:00", "sha": "f9c1858", "t": "cloud"}, {"dirty": false, "e": "2026-12-23T00:14:02+00:00", "m": "not-applicable", "n": {"a": 0, "i": 0, "in": 0, "r": 1}, "o": "refused", "r": "protection-monitor", "rb": "v1.3", "run": "protection-monitor-20261223T001359Z-6963aa", "s": "2026-12-23T00:13:59+00:00", "sha": "7c9586e", "t": "schedule"}, {"dirty": false, "e": "2026-12-22T21:10:08+00:00", "m": "claude-opus-5-5", "n": {"a": 0, "i": 0, "in": 0, "r": 0}, "o": "no-trade", "r": "daily-summary", "rb": "v1.3", "run": "daily-summary-20261222T210925Z-5e3ebc", "s": "2026-12-22T21:09:25+00:00", "sha": "869f8ec", "t": "cloud"}, {"dirty": false, "e": "2026-12-22T19:50:55+00:00", "m": "not-applicable", "n": {"a": 0, "i": 0, "in": 0, "r": 1}, "o": "refused", "r": "protection-monitor", "rb": "v1.3", "run": "protection-monitor-20261222T195052Z-cf1337", "s": "2026-12-22T19:50:52+00:00", "sha": "649712b", "t": "schedule"}, {"dirty": false, "e": "2026-12-22T17:04:31+00:00", "m": "claude-opus-5-5", "n": {"a": 0, "i": 0, "in": 0, "r": 0}, "o": "no-trade", "r": "midday", "rb": "v1.3", "run": "midday-20261222T170354Z-842417", "s": "2026-12-22T17:03:54+00:00", "sha": "c3c1fe3", "t": "cloud"}, {"dirty": false, "e": "2026-12-22T14:33:56+00:00", "m": "claude-opus-5-5", "n": {"a": 0, "i": 0, "in": 0, "r": 0}, "o": "no-trade", "r": "market-open", "rb": "v1.3", "run": "market-open-20261222T143315Z-8fc3e4", "s": "2026-12-22T14:33:15+00:00", "sha": "dcc6e6b", "t": "cloud"}, {"dirty": false, "e": "2026-12-22T11:33:57+00:00", "m": "claude-opus-5-5", "n": {"a": 0, "i": 0, "in": 0, "r": 2}, "o": "refused", "r": "pre-market", "rb": "v1.3", "run": "pre-market-20261222T113235Z-9f185d", "s": "2026-12-22T11:32:35+00:00", "sha": "4034f57", "t": "cloud"}], "since": "2026-10-12", "through": "2026-12-23", "total": 292, "unfinished": 1};

// Trade blotter from memory/BLOTTER.json (scripts/blotter.py --json: broker
// fills, FIFO). Open lots first, newest entry first; then closed round trips,
// newest exit first. Test symbols excluded: ['F'].
const TRADES = [
{"d": "2026-12-21", "s": "AVGO", "sec": "tech", "lbl": "TECH", "q": 43, "in": "399.03", "out": null, "days": 3, "pl": null, "plp": null, "spy": null, "hold": null, "pending": 0, "open": 1},
{"d": "2026-12-18", "s": "NVDA", "sec": "tech", "lbl": "TECH", "q": 140, "in": "135.89", "out": null, "days": 6, "pl": null, "plp": null, "spy": null, "hold": null, "pending": 0, "open": 1},
{"d": "2026-12-15", "s": "XOM", "sec": "enrg", "lbl": "ENERGY", "q": 64, "in": "149.79", "out": null, "days": 9, "pl": null, "plp": null, "spy": null, "hold": null, "pending": 0, "open": 1},
{"d": "2026-11-24", "s": "DUK", "sec": "oth", "lbl": "UTILITIES", "q": 70, "in": "129.55", "out": null, "days": 30, "pl": null, "plp": null, "spy": null, "hold": null, "pending": 0, "open": 1},
{"d": "2026-06-30", "s": "XLP", "sec": "etf", "lbl": "STAPLES ETF", "q": 250, "in": "83.76", "out": null, "days": 177, "pl": null, "plp": null, "spy": null, "hold": null, "pending": 0, "open": 1},
{"d": "2026-10-22", "s": "TMO", "sec": "oth", "lbl": "HEALTH CARE", "q": 15, "in": "696.57", "out": "2026-12-16 · 664.66", "days": 55, "pl": {"v": "−478.72", "up": 0}, "plp": "−4.58", "spy": "−9.77", "hold": "2026-10-22 13:44 UTC → 2026-12-16 14:34 UTC", "pending": 0, "open": 0},
{"d": "2026-11-02", "s": "LLY", "sec": "oth", "lbl": "HEALTH CARE", "q": 10, "in": "1400.98", "out": "2026-12-16 · 1325.81", "days": 44, "pl": {"v": "−751.75", "up": 0}, "plp": "−5.37", "spy": "−8.99", "hold": "2026-11-02 14:46 UTC → 2026-12-16 14:34 UTC", "pending": 0, "open": 0},
{"d": "2026-11-13", "s": "WMT", "sec": "oth", "lbl": "STAPLES", "q": 143, "in": "127.21", "out": "2026-12-16 · 119.48", "days": 33, "pl": {"v": "−1,105.50", "up": 0}, "plp": "−6.08", "spy": "−7.74", "hold": "2026-11-13 15:16 UTC → 2026-12-16 14:34 UTC", "pending": 0, "open": 0},
{"d": "2026-11-19", "s": "JPM", "sec": "oth", "lbl": "FINANCIALS", "q": 30, "in": "326.31", "out": "2026-12-14 · 296.91", "days": 25, "pl": {"v": "−882.10", "up": 0}, "plp": "−9.01", "spy": "−3.85", "hold": "2026-11-19 14:38 UTC → 2026-12-14 16:21 UTC", "pending": 0, "open": 0},
{"d": "2026-11-19", "s": "GS", "sec": "oth", "lbl": "FINANCIALS", "q": 11, "in": "884.58", "out": "2026-11-20 · 798.52", "days": 1, "pl": {"v": "−946.66", "up": 0}, "plp": "−9.73", "spy": "−5.06", "hold": "2026-11-19 14:36 UTC → 2026-11-20 17:05 UTC", "pending": 0, "open": 0},
{"d": "2026-11-05", "s": "MRK", "sec": "oth", "lbl": "HEALTH CARE", "q": 110, "in": "151.25", "out": "2026-11-18 · 139.68", "days": 13, "pl": {"v": "−1,272.36", "up": 0}, "plp": "−7.65", "spy": "−4.25", "hold": "2026-11-05 14:33 UTC → 2026-11-18 17:05 UTC", "pending": 0, "open": 0},
{"d": "2026-10-23", "s": "SLB", "sec": "enrg", "lbl": "ENERGY", "q": 277, "in": "50.08", "out": "2026-11-10 · 48.75", "days": 18, "pl": {"v": "−368.41", "up": 0}, "plp": "−2.66", "spy": "−1.60", "hold": "2026-10-23 13:36 UTC → 2026-11-10 14:32 UTC", "pending": 0, "open": 0},
{"d": "2026-09-17", "s": "XLE", "sec": "etf", "lbl": "ENERGY ETF", "q": 311, "in": "63.92", "out": "2026-11-04 · 63.13", "days": 48, "pl": {"v": "−246.24", "up": 0}, "plp": "−1.24", "spy": "+0.76", "hold": "2026-09-17 13:33 UTC → 2026-11-04 16:40 UTC", "pending": 0, "open": 0},
{"d": "2026-10-02", "s": "PSX", "sec": "enrg", "lbl": "ENERGY", "q": 57, "in": "264.20", "out": "2026-10-27 · 269.18", "days": 25, "pl": {"v": "+283.86", "up": 1}, "plp": "+1.88", "spy": "−0.13", "hold": "2026-10-02 13:40 UTC → 2026-10-27 15:27 UTC", "pending": 0, "open": 0},
{"d": "2026-10-19", "s": "GEV", "sec": "oth", "lbl": "INDUSTRIALS", "q": 21, "in": "930.12", "out": "2026-10-22 · 839.37", "days": 3, "pl": {"v": "−1,905.75", "up": 0}, "plp": "−9.76", "spy": "−0.36", "hold": "2026-10-19 13:38 UTC → 2026-10-22 14:24 UTC", "pending": 0, "open": 0},
{"d": "2026-09-28", "s": "MPC", "sec": "enrg", "lbl": "ENERGY", "q": 13, "in": "396.33", "out": "2026-10-20 · 468.37", "days": 22, "pl": {"v": "+936.52", "up": 1}, "plp": "+18.18", "spy": "−0.42", "hold": "2026-09-28 13:53 UTC → 2026-10-20 13:46 UTC", "pending": 0, "open": 0},
{"d": "2026-08-10", "s": "XLK", "sec": "etf", "lbl": "TECH ETF", "q": 112, "in": "187.85", "out": "2026-10-16 · 182.90", "days": 67, "pl": {"v": "−554.40", "up": 0}, "plp": "−2.64", "spy": "−1.32", "hold": "2026-08-10 13:47 UTC → 2026-10-16 19:07 UTC", "pending": 0, "open": 0},
{"d": "2026-06-29", "s": "XLB", "sec": "etf", "lbl": "MATERIALS ETF", "q": 412, "in": "51.07", "out": "2026-09-30 · 48.77", "days": 93, "pl": {"v": "−947.79", "up": 0}, "plp": "−4.50", "spy": "+3.98", "hold": "2026-06-29 13:37 UTC → 2026-09-30 19:50 UTC", "pending": 0, "open": 0},
{"d": "2026-06-29", "s": "XLI", "sec": "etf", "lbl": "INDUSTRIALS ETF", "q": 116, "in": "182.16", "out": "2026-09-14 · 168.58", "days": 77, "pl": {"v": "−1,575.36", "up": 0}, "plp": "−7.46", "spy": "+2.94", "hold": "2026-06-29 13:37 UTC → 2026-09-14 13:35 UTC", "pending": 0, "open": 0},
{"d": "2026-06-25", "s": "GOOGL", "sec": "tech", "lbl": "COMMS", "q": 62, "in": "336.36", "out": "2026-07-23 · 322.93", "days": 28, "pl": {"v": "−832.73", "up": 0}, "plp": "−3.99", "spy": "+0.30", "hold": "2026-06-25 13:35 UTC → 2026-07-23 13:34 UTC", "pending": 0, "open": 0},
{"d": "2026-06-25", "s": "XLF", "sec": "etf", "lbl": "FINANCIALS ETF", "q": 390, "in": "53.97", "out": "2026-06-29 · 53.83", "days": 4, "pl": {"v": "−52.85", "up": 0}, "plp": "−0.25", "spy": "−0.01", "hold": "2026-06-25 13:36 UTC → 2026-06-29 13:36 UTC", "pending": 0, "open": 0},
{"d": "2026-06-10", "s": "XOM", "sec": "enrg", "lbl": "ENERGY", "q": 142, "in": "150.14", "out": "2026-06-15 · 141.74", "days": 5, "pl": {"v": "−1,192.80", "up": 0}, "plp": "−5.59", "spy": "+2.95", "hold": "2026-06-10 13:37 UTC → 2026-06-15 17:04 UTC", "pending": 0, "open": 0},
{"d": "2026-06-03", "s": "MSFT", "sec": "tech", "lbl": "TECH", "q": 48, "in": "436.20", "out": "2026-06-09 · 401.09", "days": 6, "pl": {"v": "−1,685.28", "up": 0}, "plp": "−8.05", "spy": "−3.87", "hold": "2026-06-03 13:37 UTC → 2026-06-09 17:04 UTC", "pending": 0, "open": 0},
{"d": "2026-06-03", "s": "NVDA", "sec": "tech", "lbl": "TECH", "q": 90, "in": "219.64", "out": "2026-06-09 · 199.37", "days": 6, "pl": {"v": "−1,823.96", "up": 0}, "plp": "−9.23", "spy": "−4.58", "hold": "2026-06-03 13:38 UTC → 2026-06-09 16:40 UTC", "pending": 0, "open": 0},
{"d": "2026-05-26", "s": "MU", "sec": "tech", "lbl": "TECH", "q": 25, "in": "853.58", "out": "2026-06-04 · 1013.36", "days": 9, "pl": {"v": "+3,994.50", "up": 1}, "plp": "+18.72", "spy": "+0.30", "hold": "2026-05-26 13:43 UTC → 2026-06-04 13:33 UTC", "pending": 0, "open": 0},
{"d": "2026-05-27", "s": "AVGO", "sec": "tech", "lbl": "TECH", "q": 40, "in": "427.95", "out": "2026-06-04 · 410.09", "days": 8, "pl": {"v": "−714.57", "up": 0}, "plp": "−4.17", "spy": "+0.27", "hold": "2026-05-27 13:39 UTC → 2026-06-04 13:33 UTC", "pending": 0, "open": 0},
{"d": "2026-05-07", "s": "PLTR", "sec": "tech", "lbl": "TECH", "q": 152, "in": "136.96", "out": "2026-06-02 · 152.21", "days": 26, "pl": {"v": "+2,317.64", "up": 1}, "plp": "+11.13", "spy": "+3.14", "hold": "2026-05-07 13:37 UTC → 2026-06-02 13:57 UTC", "pending": 0, "open": 0},
{"d": "2026-05-07", "s": "XOM", "sec": "enrg", "lbl": "ENERGY", "q": 140, "in": "145.94", "out": "2026-05-27 · 146.62", "days": 20, "pl": {"v": "+95.21", "up": 1}, "plp": "+0.47", "spy": "+2.20", "hold": "2026-05-07 13:38 UTC → 2026-05-27 13:40 UTC", "pending": 0, "open": 0},
{"d": "2026-04-28", "s": "NVDA", "sec": "tech", "lbl": "TECH", "q": 90, "in": "208.64", "out": "2026-05-26 · 212.71", "days": 28, "pl": {"v": "+366.30", "up": 1}, "plp": "+1.95", "spy": "+5.28", "hold": "2026-04-28 13:31 UTC → 2026-05-26 15:54 UTC", "pending": 0, "open": 0},
{"d": "2026-05-21", "s": "WMT", "sec": "oth", "lbl": "STAPLES", "q": 175, "in": "122.44", "out": "2026-05-21 · 122.38", "days": 0, "pl": {"v": "−11.43", "up": 0}, "plp": "−0.05", "spy": "+0.00", "hold": "2026-05-21 13:37 UTC → 2026-05-21 13:38 UTC", "pending": 0, "open": 0},
{"d": "2026-05-07", "s": "AMD", "sec": "tech", "lbl": "TECH", "q": 49, "in": "414.16", "out": "2026-05-18 · 421.44", "days": 11, "pl": {"v": "+356.86", "up": 1}, "plp": "+1.76", "spy": "+0.76", "hold": "2026-05-07 13:38 UTC → 2026-05-18 14:00 UTC", "pending": 0, "open": 0},
{"d": "2026-04-28", "s": "AMD", "sec": "tech", "lbl": "TECH", "q": 62, "in": "314.97", "out": "2026-05-06 · 408.93", "days": 8, "pl": {"v": "+5,825.49", "up": 1}, "plp": "+29.83", "spy": "+2.52", "hold": "2026-04-28 13:30 UTC → 2026-05-06 14:06 UTC", "pending": 0, "open": 0},
{"d": "2026-04-28", "s": "PLTR", "sec": "tech", "lbl": "TECH", "q": 142, "in": "142.30", "out": "2026-05-06 · 132.33", "days": 8, "pl": {"v": "−1,415.78", "up": 0}, "plp": "−7.01", "spy": "+2.45", "hold": "2026-04-28 13:31 UTC → 2026-05-06 13:32 UTC", "pending": 0, "open": 0}
];

// ============ Curated: hand-written, dated by ANALYSIS_ASOF ============

// Commentary as of 2026-12-08; not a live safety certification.
// Decision tape: curated highlights, newest first.
const FEED = [
{d:"12/08", b:"sys",  x:"<b>No return without SPY's beside it</b>: the EOD routine refreshes the broker records, a session after them shows its equity only, and the figures each weekly review logged are no longer republished here (they stay in memory/WEEKLY-REVIEW.md with dated corrections)."},
{d:"12/07", b:"sys",  x:"Benchmark now <b>SPY total return between the same broker closes</b> (data/broker/, scripts/performance.py) for every phase, week and day figure, replacing the logged S&amp;P index; each comparison prints the closed trades and sessions behind it."},
{d:"10/13", b:"sys",  x:"<b>STRATEGY_VERSION unset in the cloud routine environment</b>: market-open and midday stop at the version gate (exit 5) before any broker call — owner configuration, not code. The protection monitor (Actions variable set) keeps covering the book."},
{d:"10/13", b:"sys",  x:"v1 frozen at tag <b>v1-baseline</b>: coordinator lease + intent recovery (ADR 0010) and per-run records (ADR 0012) now wrap every mutation."},
{d:"10/02", b:"trade",x:"PSX 57 @ $264.20 — second refiner. <b>validate_order exit 0</b>, bracket entry, protective leg converted to a 10% trail."},
{d:"09/30", b:"cut",  x:"XLB fixed stop fires at $48.77 after 93 days (realized P&amp;L in the blotter). Book is now energy-led."},
{d:"09/28", b:"trade",x:"MPC 13 @ $396.33 — <b>first single name since GOOGL</b>, under rule 14's composition mandate."},
{d:"09/19", b:"sys",  x:"Research 0006: full fill history pulled read-only and <b>reconciled to equity to the cent</b>. Bot +3.28% vs SPY +7.04%, Apr 27 close → Sep 18 close, broker records (data/broker/, scripts/performance.py); the ETF segment is the drag."},
{d:"09/17", b:"trade",x:"XLE 311 @ $63.92 — energy sleeve opened."},
{d:"09/14", b:"cut",  x:"XLI trailing stop fires at $168.58 after 77 days (realized P&amp;L in the blotter)."},
{d:"08/11", b:"sys",  x:"Benchmark audit: the logged S&amp;P series <b>broke chain 3×</b> (weeks 07/24, 07/31, 08/07). Superseded 12/07: the charts now use SPY between broker closes, and the logged index figures are no longer published here."},
{d:"08/10", b:"trade",x:"<b>Rule 12 fires on its own deadline</b> — XLK 112 @ $187.85. Deployment 60.4% → 80.2%, back in band after 12 sessions out; first tech exposure since the GOOGL stop."},
{d:"08/07", b:"sys",  x:"Weekly review writes <b>Rule 12 into the strategy itself</b>: below-band for 3 sessions ⇒ next market-open MUST add. Verbatim: <i>'patience was masking non-compliance.'</i>"},
{d:"07/28", b:"hold", x:"FOMC Jul 28–31: <b>no new risk into the decision</b>. Redeploy deferred again."},
{d:"07/24", b:"sys",  x:"Weekly review: <b>all-ETF book has no independent engine</b> — sourcing a single-name is 'the book's missing half'."},
{d:"07/23", b:"cut",  x:"GOOGL gaps through its stop post-Q2 (capex fear; realized P&amp;L in the blotter). Pre-market call: no re-entry into the fear. Held."},
{d:"06/30", b:"trade",x:"XLP added — <b>deployment inside the 75–85% band for the first time</b> (79.4%)."},
{d:"06/29", b:"trade",x:"Rotation: XLF out (worst sector YTD), XLI + XLB in."},
{d:"06/25", b:"trade",x:"Idle streak broken after 6 cash sessions: GOOGL + XLF."},
{d:"06/22", b:"sys",  x:"/conviction from 100% cash: 24 sources. DELL ✓ GNRC ✓ — <b>MU refused</b> (parabolic run into a binary print, consensus target below spot)."},
{d:"06/15", b:"cut",  x:"<b>XOM thesis-break cut</b> before the 7% loss rule — US-Iran deal killed the oil premium."},
{d:"06/09", b:"cut",  x:"MSFT & NVDA trailing stops fire. Full reset to cash."},
{d:"04/30", b:"hold", x:"XOM idea 6/10 — <b>below the 8/10 bar. DO NOT BUY.</b>"}
];

const RULES = [{"ok": "?", "c": "warn", "t": "Logged protection", "v": "4 trailing / 1 fixed; broker status unverified"}, {"ok": "?", "c": "warn", "t": "Historical rule compliance", "v": "not independently verified"}, {"ok": "✓", "c": "up", "t": "Logged deployment", "v": "80.0% as of 2026-12-24"}];

const RISK = [
{t:"Evidence", v:"Fills reconciled to equity to the cent at 2026-09-18 (research 0006); blotter rebuilt from broker fills each EOD", c:"up"},
{t:"Execution", v:"Every mutation under the coordinator lease with intent recovery (ADR 0010) since 2026-10-13", c:"up"},
{t:"Benchmark", v:"SPY total return (adjusted SIP closes, data/broker/) between the same closes as every bot figure; the figures the reviews logged stay in memory/WEEKLY-REVIEW.md, not republished", c:"up"}
];
