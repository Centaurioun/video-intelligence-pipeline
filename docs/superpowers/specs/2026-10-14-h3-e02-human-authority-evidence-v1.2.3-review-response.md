# H3-E02 v1.2.3 Review Response and Design

**Status:** Owner-authorized design/review only. No implementation/provider selection/activation authority.

## v1.2.2 review and compatibility check

The independent read-only review of commit `b1b08071c62cc4e46875f1e38a07e65e4cfa3bbb`, tree `1ab3307110b9d4d1f9f5c56595c18b8725b33947`, returned `ACCEPT_WITH_LIMITS`; tests: `NONE`. It accepted the explicit canonical profile, timestamp representation, logical single-record replay rule and honest storage limitation. One compatibility limit remained: actual E01/E02 identifiers needed confirmation against the profile's restricted ASCII token grammar.

Read-only inspection of the exact E01/E02 source contracts shows the concern is material. E02's `_id` validator in `src/vip_fvs/review_bundle.py` accepts any nonempty string up to 256 characters without an ASCII restriction. E01's `RefinementRequest` validates `source_revision_id` as a nonempty string but does not specify ASCII characters or a maximum length. E01-generated `refinement_id` values are presently ASCII `ref_<16 lowercase hex>`, but that does not narrow all identity fields. Therefore v1.2.2 cannot establish full compatibility for every currently valid source identity.

## v1.2.3 correction

The v1.2.3 context represents each identity-bearing string as canonical unpadded base64url of the exact UTF-8 bytes of the original string. The mapping is strict UTF-8, with no normalization, case folding, truncation or substitution; decode-and-reencode equality is mandatory. Invalid UTF-8 scalar sequences refuse. This preserves the original identity bytes while producing unambiguous ASCII JSON. There is no new contract-level length cap; existing upstream field validation continues to govern inputs, and implementations must refuse resource exhaustion rather than truncate or normalize.

This version retains all v1.2.2 requirements and limitations, including the fact that storage lock/crash durability remains unproven until a later separately authorized implementation design validates the actual backend. A fresh exact-byte independent review is requested. Owner/provider/implementation authority boundaries are unchanged.
