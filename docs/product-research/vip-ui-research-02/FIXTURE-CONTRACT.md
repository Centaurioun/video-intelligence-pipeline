# VIP-UI-02 — T1 synthetic fixture contract (fixture-v1)

**Status:** T1 fixture definition and static consistency checks complete. **Scope:** design-only synthetic data. No actual media, provider, decoder, source bytes, production API, runtime or semantic result is represented. The [execution plan](https://github.com/Centaurioun/video-intelligence-pipeline/blob/9b14f05501fdcfa3d83b8c68a546e9eef25294b0/docs/product-research/vip-ui-research-02/EXECUTION-PLAN.md) controls. Frozen fixture version; subsequent changes require an explicit versioned amendment.

## Design brief

One macOS-oriented local-first discovery application; three task-led concept layouts use the same sources, candidates, sample identities and statuses. Default language English for the concept, with Turkish and French query vocabulary retained. Media thumbnails are deliberately abstract placeholder swatches, not observed frames. The main job is to discover, inspect and retain source-attributed references, not edit video. Catalog filtering, local semantic and AI-assisted discovery remain distinct. All displayed original-media actions disabled in this fixture, including otherwise eligible point paths: no originals exist here. Only H01's simulated collection save is permitted. Unknown action defaults to deny; display capability reasons, never infer eligibility from availability.

## Fixture values (machine-readable JSON)

```json
{
  "version": "fixture-v1",
  "synthetic": true,
  "sources": [
    {
      "id": "S01",
      "label": "Studio rehearsal A",
      "occurrence": "mock-occ-S01",
      "revision": "mock-rev-S01-01",
      "stream": 0,
      "durationSeconds": 7200,
      "aspect": "16:9",
      "presence": "present",
      "identity": "fixture-verified",
      "coverage": "indexed",
      "preview": "cached",
      "actionCapabilities": {
        "inspectCached": {
          "allowed": true,
          "reason": null
        },
        "originalPlayback": {
          "allowed": false,
          "reason": "Original media not provided in design fixture"
        },
        "save": {
          "allowed": false,
          "reason": "Source-level save not modeled"
        }
      }
    },
    {
      "id": "S02",
      "label": "Stage camera B",
      "occurrence": "mock-occ-S02",
      "revision": "mock-rev-S02-01",
      "stream": 0,
      "durationSeconds": 1800,
      "aspect": "4:3",
      "presence": "absent",
      "identity": "historical-only",
      "coverage": "indexed",
      "preview": "cached",
      "actionCapabilities": {
        "inspectCached": {
          "allowed": true,
          "reason": null
        },
        "originalPlayback": {
          "allowed": false,
          "reason": "Original media not provided in design fixture"
        },
        "save": {
          "allowed": false,
          "reason": "Source-level save not modeled"
        }
      }
    },
    {
      "id": "S03",
      "label": "Vertical practice",
      "occurrence": "mock-occ-S03",
      "revision": "mock-rev-S03-01",
      "stream": 0,
      "durationSeconds": 240,
      "aspect": "9:16",
      "presence": "present",
      "identity": "fixture-verified",
      "coverage": "partial",
      "preview": "cached",
      "actionCapabilities": {
        "inspectCached": {
          "allowed": true,
          "reason": null
        },
        "originalPlayback": {
          "allowed": false,
          "reason": "Original media not provided in design fixture"
        },
        "save": {
          "allowed": false,
          "reason": "Source-level save not modeled"
        }
      }
    },
    {
      "id": "S04",
      "label": "New rehearsal",
      "occurrence": "mock-occ-S04",
      "revision": "mock-rev-S04-01",
      "stream": 0,
      "durationSeconds": 600,
      "aspect": "16:9",
      "presence": "present",
      "identity": "unverified",
      "coverage": "unindexed",
      "preview": "missing",
      "actionCapabilities": {
        "inspectCached": {
          "allowed": false,
          "reason": "No cached sample"
        },
        "originalPlayback": {
          "allowed": false,
          "reason": "Original media not provided in design fixture"
        },
        "save": {
          "allowed": false,
          "reason": "Source-level save not modeled"
        }
      }
    },
    {
      "id": "S05",
      "label": "Earlier stage revision",
      "occurrence": "mock-occ-S05",
      "revision": "mock-rev-S05-01",
      "stream": 0,
      "durationSeconds": 900,
      "aspect": "16:9",
      "presence": "changed",
      "identity": "unverified",
      "coverage": "stale",
      "preview": "historical-cache",
      "actionCapabilities": {
        "inspectCached": {
          "allowed": true,
          "reason": null
        },
        "originalPlayback": {
          "allowed": false,
          "reason": "Original media not provided in design fixture"
        },
        "save": {
          "allowed": false,
          "reason": "Source-level save not modeled"
        }
      }
    },
    {
      "id": "S06",
      "label": "Archive transfer",
      "occurrence": "mock-occ-S06",
      "revision": "mock-rev-S06-01",
      "stream": 0,
      "durationSeconds": 1200,
      "aspect": "4:3",
      "presence": "absent",
      "identity": "historical-only",
      "coverage": "partial",
      "preview": "missing",
      "actionCapabilities": {
        "inspectCached": {
          "allowed": false,
          "reason": "No cached sample"
        },
        "originalPlayback": {
          "allowed": false,
          "reason": "Original media not provided in design fixture"
        },
        "save": {
          "allowed": false,
          "reason": "Source-level save not modeled"
        }
      }
    }
  ],
  "candidates": [
    {
      "id": "H01",
      "sourceId": "S01",
      "rank": 1,
      "generation": "G1",
      "originalQuery": "fouette dönüşleri",
      "effectiveQuery": "fouetté turns",
      "kind": "POINT",
      "coordinate": {
        "kind": "fixtureNativePoint",
        "pts": 12933180,
        "timebaseNumerator": 1,
        "timebaseDenominator": 90000,
        "originPts": 0
      },
      "assertions": [
        {
          "text": "Illustrative retrieval match, not a real choreography observation",
          "class": "MATCHED",
          "basis": "invented fixture",
          "availability": "mock-only"
        }
      ],
      "actionCapabilities": {
        "preview": {
          "allowed": true,
          "reason": null
        },
        "originalPlayback": {
          "allowed": false,
          "reason": "No original media in mock"
        },
        "similarity": {
          "allowed": false,
          "reason": "Not modeled"
        },
        "save": {
          "allowed": true,
          "reason": null
        }
      }
    },
    {
      "id": "H02",
      "sourceId": "S02",
      "rank": 2,
      "generation": "G1",
      "originalQuery": "fouette dönüşleri",
      "effectiveQuery": "fouetté turns",
      "kind": "POINT",
      "coordinate": {
        "kind": "fixtureNativePoint",
        "pts": 18900000,
        "timebaseNumerator": 1,
        "timebaseDenominator": 90000,
        "originPts": 0
      },
      "assertions": [
        {
          "text": "Illustrative retrieval match, not a real choreography observation",
          "class": "MATCHED",
          "basis": "invented fixture",
          "availability": "mock-only"
        }
      ],
      "actionCapabilities": {
        "preview": {
          "allowed": true,
          "reason": null
        },
        "originalPlayback": {
          "allowed": false,
          "reason": "No original media in mock"
        },
        "similarity": {
          "allowed": false,
          "reason": "Not modeled"
        },
        "save": {
          "allowed": false,
          "reason": "Eligible collection reference not established"
        }
      }
    },
    {
      "id": "H03",
      "sourceId": "S01",
      "rank": 3,
      "generation": "G1",
      "originalQuery": "fouette dönüşleri",
      "effectiveQuery": "fouetté turns",
      "kind": "VIDEO_WINDOW",
      "coordinate": {
        "kind": "approximateSeconds",
        "start": 600,
        "end": 615
      },
      "assertions": [
        {
          "text": "Illustrative retrieval match, not a real choreography observation",
          "class": "MATCHED",
          "basis": "invented fixture",
          "availability": "mock-only"
        }
      ],
      "actionCapabilities": {
        "preview": {
          "allowed": false,
          "reason": "VIDEO_WINDOW candidate preview unavailable"
        },
        "originalPlayback": {
          "allowed": false,
          "reason": "VIDEO_WINDOW playback unavailable"
        },
        "similarity": {
          "allowed": false,
          "reason": "VIDEO_WINDOW similarity unavailable"
        },
        "save": {
          "allowed": false,
          "reason": "VIDEO_WINDOW collection unavailable"
        }
      }
    },
    {
      "id": "H04",
      "sourceId": "S03",
      "rank": 4,
      "generation": "G1",
      "originalQuery": "fouette dönüşleri",
      "effectiveQuery": "fouetté turns",
      "kind": "POINT",
      "coordinate": {
        "kind": "fixtureNativePoint",
        "pts": 8100000,
        "timebaseNumerator": 1,
        "timebaseDenominator": 90000,
        "originPts": 0
      },
      "assertions": [
        {
          "text": "Illustrative retrieval match, not a real choreography observation",
          "class": "MATCHED",
          "basis": "invented fixture",
          "availability": "mock-only"
        }
      ],
      "actionCapabilities": {
        "preview": {
          "allowed": true,
          "reason": null
        },
        "originalPlayback": {
          "allowed": false,
          "reason": "No original media in mock"
        },
        "similarity": {
          "allowed": false,
          "reason": "Not modeled"
        },
        "save": {
          "allowed": false,
          "reason": "Eligible collection reference not established"
        }
      }
    },
    {
      "id": "H05",
      "sourceId": "S01",
      "rank": 5,
      "generation": "G1",
      "originalQuery": "fouette dönüşleri",
      "effectiveQuery": "fouetté turns",
      "kind": "POINT",
      "coordinate": {
        "kind": "fixtureNativePoint",
        "pts": 64800000,
        "timebaseNumerator": 1,
        "timebaseDenominator": 90000,
        "originPts": 0
      },
      "assertions": [
        {
          "text": "Illustrative retrieval match, not a real choreography observation",
          "class": "MATCHED",
          "basis": "invented fixture",
          "availability": "mock-only"
        }
      ],
      "actionCapabilities": {
        "preview": {
          "allowed": true,
          "reason": null
        },
        "originalPlayback": {
          "allowed": false,
          "reason": "No original media in mock"
        },
        "similarity": {
          "allowed": false,
          "reason": "Not modeled"
        },
        "save": {
          "allowed": false,
          "reason": "Eligible collection reference not established"
        }
      }
    },
    {
      "id": "H06",
      "sourceId": "S05",
      "rank": 6,
      "generation": "G1",
      "originalQuery": "fouette dönüşleri",
      "effectiveQuery": "fouetté turns",
      "kind": "POINT",
      "coordinate": {
        "kind": "fixtureNativePoint",
        "pts": 27000000,
        "timebaseNumerator": 1,
        "timebaseDenominator": 90000,
        "originPts": 0
      },
      "assertions": [
        {
          "text": "Illustrative retrieval match, not a real choreography observation",
          "class": "MATCHED",
          "basis": "invented fixture",
          "availability": "mock-only"
        }
      ],
      "actionCapabilities": {
        "preview": {
          "allowed": false,
          "reason": "Stale candidate binding"
        },
        "originalPlayback": {
          "allowed": false,
          "reason": "No original media in mock"
        },
        "similarity": {
          "allowed": false,
          "reason": "Not modeled"
        },
        "save": {
          "allowed": false,
          "reason": "Stale candidate binding"
        }
      }
    }
  ],
  "samples": [
    {
      "id": "S01-P1",
      "sourceId": "S01",
      "requestedSeconds": 1029,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S01-P2",
      "sourceId": "S01",
      "requestedSeconds": 2057,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S01-P3",
      "sourceId": "S01",
      "requestedSeconds": 3086,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S01-P4",
      "sourceId": "S01",
      "requestedSeconds": 4114,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S01-P5",
      "sourceId": "S01",
      "requestedSeconds": 5143,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S01-P6",
      "sourceId": "S01",
      "requestedSeconds": 6171,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S02-P1",
      "sourceId": "S02",
      "requestedSeconds": 257,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S02-P2",
      "sourceId": "S02",
      "requestedSeconds": 514,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S02-P3",
      "sourceId": "S02",
      "requestedSeconds": 771,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S02-P4",
      "sourceId": "S02",
      "requestedSeconds": 1029,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S02-P5",
      "sourceId": "S02",
      "requestedSeconds": 1286,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S02-P6",
      "sourceId": "S02",
      "requestedSeconds": 1543,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S03-P1",
      "sourceId": "S03",
      "requestedSeconds": 34,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S03-P2",
      "sourceId": "S03",
      "requestedSeconds": 69,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S03-P3",
      "sourceId": "S03",
      "requestedSeconds": 103,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S03-P4",
      "sourceId": "S03",
      "requestedSeconds": 137,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S03-P5",
      "sourceId": "S03",
      "requestedSeconds": 171,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S03-P6",
      "sourceId": "S03",
      "requestedSeconds": 206,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": false
    },
    {
      "id": "S05-P1",
      "sourceId": "S05",
      "requestedSeconds": 129,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": true
    },
    {
      "id": "S05-P2",
      "sourceId": "S05",
      "requestedSeconds": 257,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": true
    },
    {
      "id": "S05-P3",
      "sourceId": "S05",
      "requestedSeconds": 386,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": true
    },
    {
      "id": "S05-P4",
      "sourceId": "S05",
      "requestedSeconds": 514,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": true
    },
    {
      "id": "S05-P5",
      "sourceId": "S05",
      "requestedSeconds": 643,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": true
    },
    {
      "id": "S05-P6",
      "sourceId": "S05",
      "requestedSeconds": 771,
      "basis": "synthetic requested offset, not decoded or measured frame",
      "historical": true
    }
  ],
  "session": {
    "generation": "G1",
    "query": "fouette dönüşleri",
    "effectiveQuery": "fouetté turns",
    "mode": "local-semantic-mock",
    "scope": "six invented sources",
    "rankedIds": [
      "H01",
      "H02",
      "H03",
      "H04",
      "H05",
      "H06"
    ],
    "selectedId": "H01",
    "collectionIds": []
  },
  "viewPreferences": {
    "workspace": "Library",
    "navigation": "Library",
    "viewMode": "grid",
    "density": "balanced",
    "theme": "system",
    "inspectorOpen": false,
    "scrollAnchor": "S01",
    "focusId": "S01"
  },
  "cases": {
    "stale": {
      "current": "G2",
      "incoming": "G1",
      "expected": "ignore"
    },
    "aiConnection": "disconnected",
    "localRuntime": "unavailable",
    "results": [
      "loading",
      "empty",
      "ready"
    ],
    "catalogPagination": {
      "generatedIds": [
        "PAGE-MOCK-1",
        "PAGE-MOCK-2",
        "PAGE-MOCK-3",
        "PAGE-MOCK-4",
        "PAGE-MOCK-5",
        "PAGE-MOCK-6",
        "PAGE-MOCK-7",
        "PAGE-MOCK-8",
        "PAGE-MOCK-9",
        "PAGE-MOCK-10",
        "PAGE-MOCK-11",
        "PAGE-MOCK-12",
        "PAGE-MOCK-13",
        "PAGE-MOCK-14",
        "PAGE-MOCK-15",
        "PAGE-MOCK-16",
        "PAGE-MOCK-17",
        "PAGE-MOCK-18",
        "PAGE-MOCK-19",
        "PAGE-MOCK-20",
        "PAGE-MOCK-21",
        "PAGE-MOCK-22",
        "PAGE-MOCK-23",
        "PAGE-MOCK-24",
        "PAGE-MOCK-25",
        "PAGE-MOCK-26",
        "PAGE-MOCK-27",
        "PAGE-MOCK-28",
        "PAGE-MOCK-29",
        "PAGE-MOCK-30",
        "PAGE-MOCK-31",
        "PAGE-MOCK-32",
        "PAGE-MOCK-33",
        "PAGE-MOCK-34",
        "PAGE-MOCK-35",
        "PAGE-MOCK-36",
        "PAGE-MOCK-37",
        "PAGE-MOCK-38",
        "PAGE-MOCK-39",
        "PAGE-MOCK-40",
        "PAGE-MOCK-41",
        "PAGE-MOCK-42",
        "PAGE-MOCK-43",
        "PAGE-MOCK-44",
        "PAGE-MOCK-45",
        "PAGE-MOCK-46",
        "PAGE-MOCK-47",
        "PAGE-MOCK-48",
        "PAGE-MOCK-49",
        "PAGE-MOCK-50",
        "PAGE-MOCK-51"
      ],
      "pageSize": 50,
      "total": null,
      "expected": "50 shown; total unknown"
    },
    "groupedSourceS01": [
      "H01",
      "H03",
      "H05"
    ],
    "catalogFilter": {
      "input": "Stage",
      "expected": [
        "S02",
        "S05"
      ],
      "semanticRequest": false
    }
  }
}
```

## Matched task cases

| ID | Task and expected outcome |
|---|---|
| J1 | Filter "Stage" without semantic call. S02 is discoverable while drive absent, cache available; never imply deleted. S05 remains historical/changed. |
| J2 | Submit Turkish query intentionally; show effective French terminology/English phrase, G1, fixed ranked IDs and mock scope. |
| J3 | Source group S01 contains H01/H03/H05; retain raw ranks 1–6 and H01 selection when ungrouped. Grouping is presentation, not deduplication. |
| J4 | Inspect S01 duration-spread synthetic sample sequence and selected point 02:23.702. H03 shows approximate 10:00–10:15, candidate preview/play/similar/save denied; source overview is separate. |
| J5 | Mock save H01 once (idempotent); navigate to collection and back with query, rank and selected ID. No real persistence. |
| J6 | S02 offline/cached, S03 partial, S04 unindexed/missing, S05 changed/stale/historical, S06 offline/missing. 50 of 51+ fake regression entries: unknown total stays unknown. G1 arrival after G2 ignored in prototype. |
| J7 | Keyboard access and separate sample-step control, visible focus, logical return; reduced motion intent. Actual native accessibility NOT_OBSERVED. |
| J8 | Show disconnected AI, local-semantic unavailable alternative, catalog still usable; explicit user choice, no silent fallback. |

## Consistency receipt

Executed JavaScript checks on the fixture object before publication (not application tests): uniqueSourceIds=PASS; uniqueOccurrences=PASS; uniqueHitIds=PASS; allReferences=PASS; ranks=PASS; pts=PASS; windowDenied=PASS; onlyH01Save=PASS; offlineDenied=PASS; staleDenied=PASS; noOriginal=PASS; samplesBounded=PASS; pagination=PASS; filterNoSemantic=PASS. 14/14 fixture checks passed. No measured retrieval, decoded frames, user study, local workspace verifier, Gitleaks, or real backend operation. Readback verification and later prototype tests separate. Source-native example arithmetic only: 12,933,180 / 90,000 = 143.702 seconds; a fixture point, not real evidence.

**Ruling:** All original playback in fixture disabled, even H01, because no real media provided. S02 save denied because durable eligibility not established; H03 all four candidate operations denied. S05 historical source preview may be displayed explicitly as historical; stale H06 candidate actions denied. Costs: playback and actual persistence remain untested, rather than falsely simulated as qualified.

**Next READY:** T2 editable Figma concepts on this exact fixture version. No native implementation or operational authorization.
