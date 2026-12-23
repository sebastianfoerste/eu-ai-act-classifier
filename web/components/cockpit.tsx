"use client";

import {
  AlertTriangle,
  CheckCircle2,
  ClipboardCheck,
  Download,
  FileText,
  Plus,
  Printer,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  errorText,
  evidenceExport,
  evidenceFilename,
  evidenceKey,
  evidencePayload,
  evidenceViewPayload,
  rowNames,
  settleEvidenceSave,
  type EvidenceDraft,
  type EvidenceRowFeedback,
  type EvidenceView,
  type EvidenceViewItem,
} from "../lib/evidence";
import { formatLabel, labelFor, type LabelNamespace } from "../lib/labels";
import { printDocument } from "../lib/print";
import { ObligationTracker, StatusPill } from "./obligation-tracker";
import { PrintableArtifact } from "./printable-artifact";
import { baseProfile, emptyDerogation, inventory } from "../lib/samples";
import { ThemeToggle } from "./theme-toggle";
import { TriStateControl } from "./tri-state-control";
import type {
  ArtifactPreview,
  ArtifactResponse,
  AISystemInventory,
  ClassificationReport,
  InventoryItem,
  NullableBoolean,
  RegulatorySource,
  ReviewDossier,
  SchemaPayload,
  SystemProfile,
} from "../lib/types";

// The values of SystemProfile.enterprise_size (models.EnterpriseSize); wording only.
const ENTERPRISE_SIZES = ["sme", "smc", "other"];

const fallbackSchema: SchemaPayload = {
  roles: ["provider", "deployer", "importer", "distributor", "authorized_representative"],
  annex_iii_areas: ["III.2", "III.4.a", "III.5.b", "III.5.c"],
  annex_i_sections: ["A", "B"],
  prohibited_practices: [],
  excluded_use_flags: [],
  artifacts: [
    "art-6-4-assessment",
    "fria",
    "annex-iv-checklist",
    "post-market-monitoring-plan",
    "serious-incident-register",
    "gpai-model-documentation",
    "training-content-summary",
  ],
  review_posture: "draft_only_human_review_required",
};

export function Cockpit() {
  const [schema, setSchema] = useState<SchemaPayload>(fallbackSchema);
  const [sources, setSources] = useState<RegulatorySource[]>([]);
  const [systemInventory, setSystemInventory] = useState<AISystemInventory | null>(null);
  const [profile, setProfile] = useState<SystemProfile>(() => cloneProfile(inventory[0].profile));
  const [selectedId, setSelectedId] = useState(inventory[0].id);
  const [includeAdvisory, setIncludeAdvisory] = useState(true);
  const [report, setReport] = useState<ClassificationReport | null>(null);
  const [artifacts, setArtifacts] = useState<ArtifactResponse | null>(null);
  const [dossier, setDossier] = useState<ReviewDossier | null>(null);
  const [activeArtifact, setActiveArtifact] = useState("fria");
  const [status, setStatus] = useState("Ready");
  const [error, setError] = useState("");
  const [reviewNote, setReviewNote] = useState("");
  const [reviewNotes, setReviewNotes] = useState<string[]>([]);
  // The obligation tracker (ADR 0006): the bridge's view for the system on screen, and
  // the cleaned profile that produced the report it describes.
  const [evidenceView, setEvidenceView] = useState<EvidenceView | null>(null);
  const [classifiedProfile, setClassifiedProfile] = useState<SystemProfile | null>(null);
  const [evidenceBusy, setEvidenceBusy] = useState(false);
  const [evidenceMessage, setEvidenceMessage] = useState("");
  // Each row's last save outcome, by evidenceKey.
  const [evidenceFeedback, setEvidenceFeedback] = useState<Record<string, EvidenceRowFeedback>>({});
  // Counts classification runs and new intakes, so a slow answer (tracker, dossier or
  // save) for an earlier selection is dropped.
  const latestRun = useRef(0);

  useEffect(() => {
    void loadMetadata();
    void runClassification(inventory[0].profile, includeAdvisory);
    // The initial run intentionally uses the first inventory profile.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const activeArtifactPreview = useMemo(() => {
    if (!artifacts?.artifacts.length) {
      return null;
    }
    return (
      artifacts.artifacts.find((artifact) => artifact.name === activeArtifact) ??
      artifacts.artifacts[0]
    );
  }, [activeArtifact, artifacts]);

  // Nothing is printable while a classification runs: the preview still shows the
  // previous system's artifacts until the new dossier arrives.
  const printable = useMemo(
    () =>
      activeArtifactPreview && status !== "Classifying"
        ? printDocument(
            dossier?.draft_notice,
            labelFor("artifacts", activeArtifactPreview.name),
            artifacts?.system ?? profile.name,
            activeArtifactPreview.content,
          )
        : null,
    [activeArtifactPreview, artifacts, dossier, profile.name, status],
  );

  // A printed or saved-as-PDF artifact carries "DRAFT" in its document title, whether
  // printing starts from the button below or from the browser's own menu.
  useEffect(() => {
    if (!printable) {
      return;
    }
    let previous = "";
    const before = () => {
      previous = document.title;
      document.title = printable.title;
    };
    const after = () => {
      if (previous) {
        document.title = previous;
      }
    };
    window.addEventListener("beforeprint", before);
    window.addEventListener("afterprint", after);
    return () => {
      window.removeEventListener("beforeprint", before);
      window.removeEventListener("afterprint", after);
    };
  }, [printable]);

  async function loadMetadata() {
    try {
      const [schemaResult, sourceResult] = await Promise.all([
        fetchJson<SchemaPayload>("/api/schema"),
        fetchJson<RegulatorySource[]>("/api/sources"),
      ]);
      setSchema(schemaResult);
      setSources(sourceResult);
      const inventoryResult = await fetchJson<AISystemInventory>("/api/inventory");
      setSystemInventory(inventoryResult);
    } catch (metadataError) {
      setError(String(metadataError));
    }
  }

  // systemId is passed by selectInventoryItem: it sets selectedId in the same tick, and
  // this closure would still read the previous system.
  async function runClassification(nextProfile = profile, advisory = includeAdvisory, systemId = selectedId) {
    setStatus("Classifying");
    setError("");
    setEvidenceView(null);
    setEvidenceMessage("");
    setEvidenceFeedback({});
    const clean = cleanProfile(nextProfile);
    const run = ++latestRun.current;
    const payload = { profile: clean, include_advisory: advisory };
    if (systemId !== "new") {
      // Runs alongside the dossier request; the bridge classifies the same profile.
      void postJson<EvidenceView>("/api/collaboration", evidenceViewPayload(systemId, clean))
        .then((view) => {
          if (run === latestRun.current) {
            setEvidenceView(view);
            setClassifiedProfile(clean);
          }
        })
        .catch((viewError: unknown) => {
          if (run === latestRun.current) {
            setEvidenceMessage(`The evidence tracker could not load: ${errorText(viewError)}`);
          }
        });
    } else {
      setClassifiedProfile(null);
    }
    try {
      const dossierResult = await postJson<ReviewDossier>("/api/dossier", { ...payload, artifact: "all" });
      if (run !== latestRun.current) {
        return;
      }
      const artifactResult = artifactResponseFromDossier(dossierResult);
      setReport(dossierResult.classification_report);
      setArtifacts(artifactResult);
      setDossier(dossierResult);
      if (!artifactResult.artifacts.some((artifact) => artifact.name === activeArtifact)) {
        setActiveArtifact(artifactResult.artifacts[0]?.name ?? "fria");
      }
      setStatus("Reviewed by engine");
    } catch (classificationError) {
      if (run !== latestRun.current) {
        return;
      }
      setError(String(classificationError));
      setStatus("Needs attention");
    }
  }

  function selectInventoryItem(item: InventoryItem) {
    const cloned = cloneProfile(item.profile);
    setSelectedId(item.id);
    setProfile(cloned);
    setReviewNotes([]);
    void runClassification(cloned, includeAdvisory, item.id);
  }

  function updateProfile<K extends keyof SystemProfile>(key: K, value: SystemProfile[K]) {
    setProfile((current) => ({ ...current, [key]: value }));
  }

  function updateDerogation(key: keyof SystemProfile["derogation"], value: boolean) {
    setProfile((current) => ({
      ...current,
      derogation: { ...current.derogation, [key]: value },
    }));
  }

  function toggleArray(key: "roles" | "excluded_use_flags" | "prohibited_practices", value: string) {
    setProfile((current) => {
      const existing = new Set(current[key]);
      if (existing.has(value)) {
        existing.delete(value);
      } else {
        existing.add(value);
      }
      const nextValues = Array.from(existing);
      return { ...current, [key]: nextValues.length ? nextValues : key === "roles" ? ["provider"] : [] };
    });
  }

  function addReviewNote() {
    const trimmed = reviewNote.trim();
    if (!trimmed) {
      return;
    }
    setReviewNotes((current) => [trimmed, ...current]);
    setReviewNote("");
  }

  function loadBlank() {
    const blank = cloneProfile({ ...baseProfile, name: "New AI system", derogation: { ...emptyDerogation } });
    setSelectedId("new");
    setProfile(blank);
    setReport(null);
    setArtifacts(null);
    setDossier(null);
    setReviewNotes([]);
    // Drops any classification still running, so its dossier cannot land on the blank intake.
    latestRun.current += 1;
    setStatus("Ready");
    setEvidenceView(null);
    setClassifiedProfile(null);
    setEvidenceMessage("");
    setEvidenceFeedback({});
  }

  async function saveEvidence(item: EvidenceViewItem, draft: EvidenceDraft): Promise<EvidenceRowFeedback | null> {
    if (!evidenceView || !classifiedProfile || evidenceBusy) {
      return null;
    }
    const systemId = evidenceView.systemId;
    const profileOnScreen = classifiedProfile;
    const key = evidenceKey(item);
    const name =
      rowNames(
        evidenceView.lanes.flatMap((lane) => lane.items),
        (actor) => labelFor("roles", actor),
      ).get(key) ?? item.article;
    // A classification or new intake started while the save runs makes its answer, and
    // any message about it, out of date.
    const run = latestRun.current;
    setEvidenceBusy(true);
    setEvidenceFeedback(({ [key]: _previous, ...others }) => others);
    try {
      // The profile that produced the report on screen, never the live intake, so the
      // stored digest is the one for the rows the reviewer saw.
      const result = await settleEvidenceSave({
        name,
        save: () => postJson<EvidenceView>("/api/collaboration", evidencePayload(systemId, profileOnScreen, item, draft)),
        reload: () => postJson<EvidenceView>("/api/collaboration", evidenceViewPayload(systemId, profileOnScreen)),
        isCurrent: () => run === latestRun.current,
      });
      if (!result) {
        return null;
      }
      if (result.view) {
        setEvidenceView(result.view);
      }
      setEvidenceFeedback((current) => ({ ...current, [key]: result.feedback }));
      return result.feedback;
    } finally {
      setEvidenceBusy(false);
    }
  }

  function downloadEvidence() {
    if (!evidenceView) {
      return;
    }
    const blob = new Blob([evidenceExport(evidenceView)], { type: "application/json;charset=utf-8" });
    const href = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = href;
    anchor.download = evidenceFilename(evidenceView);
    anchor.click();
    URL.revokeObjectURL(href);
  }

  function downloadArtifact(artifact: ArtifactPreview | null) {
    if (!artifact) {
      return;
    }
    const blob = new Blob([artifact.content], { type: "text/markdown;charset=utf-8" });
    const href = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = href;
    anchor.download = artifact.filename;
    anchor.click();
    URL.revokeObjectURL(href);
  }

  function downloadDossier() {
    if (!dossier) {
      return;
    }
    const payload = {
      ...dossier,
      cockpit_reviewer_notes: reviewNotes,
      cockpit_export_notice:
        "Draft-only review dossier. Local reviewer notes are included for handoff and do not constitute legal approval.",
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json;charset=utf-8" });
    const href = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = href;
    anchor.download = `${safeFilename(dossier.system)}-eu-ai-act-review-dossier.json`;
    anchor.click();
    URL.revokeObjectURL(href);
  }

  const sourceRows = report?.source_manifest.length ? report.source_manifest : sources;
  const isClassifying = status === "Classifying";

  return (
    <main className="shell">
      <header className="topbar">
        <div>
          <h1>EU AI Act Classifier</h1>
          <p>{status}</p>
        </div>
        <div className="toolbar" aria-label="Cockpit actions">
          <StatusPill label={report ? riskLabel(report.risk_tier) : "No result"} tone={riskTone(report?.risk_tier)} />
          <button
            className="iconButton"
            type="button"
            title="Run classification"
            aria-label="Run classification"
            aria-busy={isClassifying}
            disabled={isClassifying}
            onClick={() => void runClassification()}
          >
            <RefreshCw size={18} aria-hidden />
          </button>
          <button className="iconButton" type="button" title="New intake" aria-label="Start new intake" onClick={loadBlank}>
            <Plus size={18} aria-hidden />
          </button>
          <ThemeToggle />
        </div>
      </header>

      {error ? (
        <div className="errorBanner" role="alert">
          <strong>Classification bridge needs attention.</strong>
          <span>{error}</span>
          <button className="secondaryButton" type="button" onClick={() => void loadMetadata()}>
            Retry metadata
          </button>
        </div>
      ) : null}

      <div className="cockpitGrid">
        <section className="panel inventoryPanel" aria-labelledby="inventory-heading">
          <div className="panelHeader">
            <div>
              <h2 id="inventory-heading">Inventory</h2>
              <p>{inventory.length} sample systems</p>
            </div>
            <ShieldCheck size={18} aria-hidden />
          </div>
          <div className="inventoryList">
            {inventory.map((item) => (
              <button
                className={`inventoryItem ${selectedId === item.id ? "selected" : ""}`}
                key={item.id}
                type="button"
                onClick={() => selectInventoryItem(item)}
              >
                <span>{item.name}</span>
                <small>{item.owner}</small>
              </button>
            ))}
          </div>
        </section>

        <section className="panel intakePanel" aria-labelledby="intake-heading">
          <div className="panelHeader">
            <div>
              <h2 id="intake-heading">Guided Intake</h2>
              <p>{profile.name || "Unnamed system"}</p>
            </div>
            <button
              className="primaryButton"
              type="button"
              disabled={isClassifying}
              aria-busy={isClassifying}
              onClick={() => void runClassification()}
            >
              <ClipboardCheck size={16} aria-hidden />
              {isClassifying ? "Classifying" : "Classify"}
            </button>
          </div>

          <div className="formGrid">
            <TextField label="System name" value={profile.name} onChange={(value) => updateProfile("name", value)} />
            <TextField label="Sector" value={profile.sector} onChange={(value) => updateProfile("sector", value)} />
            <TextField
              label="Intended purpose"
              value={profile.purpose}
              onChange={(value) => updateProfile("purpose", value)}
            />
            <TextField
              label="Purpose source"
              value={profile.intended_purpose_source}
              onChange={(value) => updateProfile("intended_purpose_source", value)}
            />
          </div>

          <label className="field fieldWide">
            <span>Description</span>
            <textarea
              value={profile.description}
              onChange={(event) => updateProfile("description", event.target.value)}
              rows={3}
            />
          </label>

          <div className="sectionGrid">
            <div>
              <h3>Scope</h3>
              <TriStateControl label="AI system" value={profile.is_ai_system} onChange={(value) => updateProfile("is_ai_system", value)} />
              <TriStateControl label="EU nexus" value={profile.eu_nexus} onChange={(value) => updateProfile("eu_nexus", value)} />
              <TriStateControl
                label="Significant change"
                value={profile.significant_change_after_application_date}
                onChange={(value) => updateProfile("significant_change_after_application_date", value)}
              />
              <Toggle
                label="Public-authority use"
                checked={profile.public_authority_use}
                onChange={(checked) => updateProfile("public_authority_use", checked)}
              />
              <TextField
                label="Placed on market (YYYY-MM-DD)"
                value={profile.placing_on_market_date ?? ""}
                onChange={(value) => updateProfile("placing_on_market_date", value)}
              />
              <TextField
                label="Put into service (YYYY-MM-DD)"
                value={profile.putting_into_service_date ?? ""}
                onChange={(value) => updateProfile("putting_into_service_date", value)}
              />
              <TextField
                label="Assessment date (YYYY-MM-DD)"
                value={profile.assessment_date ?? ""}
                onChange={(value) => updateProfile("assessment_date", value)}
              />
              <MultiCheck
                label="Excluded-use flags"
                namespace="excluded_use_flags"
                options={schema.excluded_use_flags}
                selected={profile.excluded_use_flags}
                onToggle={(value) => toggleArray("excluded_use_flags", value)}
              />
            </div>

            <div>
              <h3>Actors</h3>
              <MultiCheck
                label="Roles"
                namespace="roles"
                options={schema.roles}
                selected={profile.roles}
                onToggle={(value) => toggleArray("roles", value)}
              />
              <TriStateControl
                label="Public-authority deployer (or acting on its behalf)"
                value={profile.deployer_public_authority}
                onChange={(value) => updateProfile("deployer_public_authority", value)}
              />
              <TriStateControl
                label="Public-law deployer"
                value={profile.deployer_public_law_body}
                onChange={(value) => updateProfile("deployer_public_law_body", value)}
              />
              <TriStateControl
                label="Private public-service deployer"
                value={profile.deployer_private_public_service}
                onChange={(value) => updateProfile("deployer_private_public_service", value)}
              />
              <Toggle
                label="Non-EU provider"
                checked={profile.provider_established_outside_eu}
                onChange={(checked) => updateProfile("provider_established_outside_eu", checked)}
              />
              <TriStateControl
                label="Authorised representative"
                value={profile.has_authorised_representative}
                onChange={(value) => updateProfile("has_authorised_representative", value)}
              />
            </div>

            <div>
              <h3>High Risk</h3>
              <label className="field">
                <span>Annex III area</span>
                <select
                  value={profile.annex_iii_area ?? ""}
                  onChange={(event) => updateProfile("annex_iii_area", event.target.value || null)}
                >
                  <option value="">None</option>
                  {schema.annex_iii_areas.map((area) => (
                    <option key={area} value={area}>
                      {labelFor("annex_iii_area", area)}
                    </option>
                  ))}
                </select>
              </label>
              <TriStateControl
                label="Used to detect financial fraud (Annex III(5)(b))"
                value={profile.used_for_financial_fraud_detection}
                onChange={(value) => updateProfile("used_for_financial_fraud_detection", value)}
              />
              <Toggle
                label="Annex I safety component"
                checked={profile.annex_i_safety_component}
                onChange={(checked) => updateProfile("annex_i_safety_component", checked)}
              />
              <Toggle
                label="Third-party assessment"
                checked={profile.annex_i_third_party_assessment}
                onChange={(checked) => updateProfile("annex_i_third_party_assessment", checked)}
              />
              <TriStateControl
                label="Assessment solely for non-health-and-safety risks (Art. 6(1c))"
                value={profile.annex_i_assessment_solely_non_health_safety}
                onChange={(value) => updateProfile("annex_i_assessment_solely_non_health_safety", value)}
              />
              <TriStateControl
                label="Safety component solely for non-safety aspects (Art. 6(1a))"
                value={profile.annex_i_component_non_safety_aspects_only}
                onChange={(value) => updateProfile("annex_i_component_non_safety_aspects_only", value)}
              />
              <TriStateControl
                label="Failure would endanger health and safety (Art. 6(1b))"
                value={profile.annex_i_failure_endangers_health_safety}
                onChange={(value) => updateProfile("annex_i_failure_endangers_health_safety", value)}
              />
              <label className="field">
                <span>Annex I section</span>
                <select
                  value={profile.annex_i_section ?? ""}
                  onChange={(event) => updateProfile("annex_i_section", event.target.value || null)}
                >
                  <option value="">Not given (Section A)</option>
                  {schema.annex_i_sections.map((section) => (
                    <option key={section} value={section}>
                      Section {section}
                    </option>
                  ))}
                </select>
              </label>
              <Toggle
                label="Substantial modification"
                checked={profile.substantially_modifies_system}
                onChange={(checked) => updateProfile("substantially_modifies_system", checked)}
              />
              <Toggle
                label="Own-name placement"
                checked={profile.puts_name_or_trademark_on_system}
                onChange={(checked) => updateProfile("puts_name_or_trademark_on_system", checked)}
              />
              <label className="field">
                <span>Provider size (Art. 3(14a), (14b))</span>
                <select
                  value={profile.enterprise_size ?? ""}
                  onChange={(event) => updateProfile("enterprise_size", event.target.value || null)}
                >
                  <option value="">Not stated</option>
                  {ENTERPRISE_SIZES.map((size) => (
                    <option key={size} value={size}>
                      {labelFor("enterprise_size", size)}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            <div>
              <h3>GPAI And Transparency</h3>
              <Toggle
                label="GPAI model"
                checked={profile.is_gpai_model}
                onChange={(checked) => updateProfile("is_gpai_model", checked)}
              />
              <NumberField
                label="Training FLOP"
                value={profile.training_flops}
                onChange={(value) => updateProfile("training_flops", value)}
              />
              <Toggle
                label="Systemic designation"
                checked={profile.gpai_systemic_risk_designated}
                onChange={(checked) => updateProfile("gpai_systemic_risk_designated", checked)}
              />
              <TextField
                label="Model placed on market (YYYY-MM-DD)"
                value={profile.gpai_model_placing_on_market_date ?? ""}
                onChange={(value) => updateProfile("gpai_model_placing_on_market_date", value)}
              />
              <Toggle
                label="Natural-person interaction"
                checked={profile.interacts_with_natural_persons}
                onChange={(checked) => updateProfile("interacts_with_natural_persons", checked)}
              />
              <Toggle
                label="Synthetic content generation"
                checked={profile.generates_synthetic_content}
                onChange={(checked) => updateProfile("generates_synthetic_content", checked)}
              />
              <Toggle
                label="Emotion recognition or biometric categorisation"
                checked={profile.deploys_emotion_or_biometric_categorisation}
                onChange={(checked) => updateProfile("deploys_emotion_or_biometric_categorisation", checked)}
              />
              <Toggle
                label="Deepfake generation"
                checked={profile.generates_deepfakes}
                onChange={(checked) => updateProfile("generates_deepfakes", checked)}
              />
            </div>
          </div>

          <div className="sectionGrid compact">
            <div>
              <h3>Article 6(3)</h3>
              {(Object.keys(profile.derogation) as Array<keyof SystemProfile["derogation"]>).map((key) => (
                <Toggle
                  key={key}
                  label={labelFor("derogation", key)}
                  checked={profile.derogation[key]}
                  onChange={(checked) => updateDerogation(key, checked)}
                />
              ))}
            </div>
            <div>
              <h3>Prohibited Practices</h3>
              <MultiCheck
                label="Art. 5 flags"
                namespace="prohibited_practices"
                options={schema.prohibited_practices}
                selected={profile.prohibited_practices}
                onToggle={(value) => toggleArray("prohibited_practices", value)}
              />
            </div>
          </div>
        </section>

        <aside className="panel reviewPanel" aria-labelledby="review-heading">
          <div className="panelHeader">
            <div>
              <h2 id="review-heading">Review</h2>
              <p>{report?.disposition ?? "No report"}</p>
            </div>
            {report?.disposition === "requires_review" ? (
              <AlertTriangle size={18} aria-hidden />
            ) : (
              <CheckCircle2 size={18} aria-hidden />
            )}
          </div>

          <RiskMap report={report} />

          <div className="reviewBlock">
            <div className="blockHeader">
              <h3>Open Questions</h3>
              <span>{report?.open_questions.length ?? 0}</span>
            </div>
            <ul className="questionList">
              {report?.open_questions.length ? (
                report.open_questions.map((question) => <li key={question}>{question}</li>)
              ) : (
                <li>No open questions recorded.</li>
              )}
            </ul>
          </div>

          <div className="reviewBlock">
            <div className="blockHeader">
              <h3>Reviewer Notes</h3>
              <span>{reviewNotes.length}</span>
            </div>
            <textarea
              aria-label="Review note"
              value={reviewNote}
              onChange={(event) => setReviewNote(event.target.value)}
              rows={3}
            />
            <button className="secondaryButton" type="button" onClick={addReviewNote}>
              <Plus size={15} aria-hidden />
              Add note
            </button>
            <ul className="notesList">
              {reviewNotes.map((note) => (
                <li key={note}>{note}</li>
              ))}
            </ul>
          </div>

          <label className="toggleLine">
            <input
              type="checkbox"
              checked={includeAdvisory}
              onChange={(event) => setIncludeAdvisory(event.target.checked)}
            />
            <span>Advisory overlay</span>
          </label>
        </aside>
      </div>

      {systemInventory ? <SystemInventoryPanel inventory={systemInventory} /> : null}

      <ObligationTracker
        report={report}
        view={evidenceView}
        disabled={isClassifying || evidenceBusy || selectedId === "new"}
        message={selectedId === "new" ? "The blank intake keeps no evidence. Pick an inventory system to track evidence." : evidenceMessage}
        feedback={evidenceFeedback}
        onSave={saveEvidence}
        onExport={downloadEvidence}
      />

      <div className="lowerGrid">
        <section className="panel provenancePanel" aria-labelledby="provenance-heading">
          <div className="panelHeader">
            <div>
              <h2 id="provenance-heading">Source Provenance</h2>
              <p>{sourceRows.length} registry entries</p>
            </div>
            <ShieldCheck size={18} aria-hidden />
          </div>
          <div className="sourceList">
            {sourceRows.map((source) => (
              <a href={source.url} key={source.source_id} rel="noreferrer" target="_blank">
                <strong>{source.citation_label}</strong>
                <span>{labelFor("source_status", source.legal_status)}</span>
                <small>Retrieved {source.retrieved_on}</small>
              </a>
            ))}
          </div>
        </section>

        <section className="panel exportPanel" aria-labelledby="export-heading">
          <div className="panelHeader">
            <div>
              <h2 id="export-heading">Export Pack</h2>
              <p>{artifacts?.review_status ?? "draft_only_human_review_required"}</p>
            </div>
            <div className="toolbar">
              <button
                className="iconButton"
                type="button"
                title="Download full review dossier"
                aria-label="Download full review dossier"
                disabled={!dossier}
                onClick={downloadDossier}
              >
                <FileText size={18} aria-hidden />
              </button>
              <button
                className="iconButton"
                type="button"
                title="Download draft artifact"
                aria-label="Download selected draft artifact"
                disabled={!activeArtifactPreview}
                onClick={() => downloadArtifact(activeArtifactPreview)}
              >
                <Download size={18} aria-hidden />
              </button>
              <button
                className="iconButton"
                type="button"
                title="Print or save the draft artifact as PDF"
                aria-label="Print selected draft artifact"
                disabled={!printable}
                onClick={() => window.print()}
              >
                <Printer size={18} aria-hidden />
              </button>
            </div>
          </div>
          {isClassifying ? (
            <p className="emptyState" aria-live="polite">
              Preparing draft review artifacts from the current profile.
            </p>
          ) : artifacts ? (
            <>
              <label className="field">
                <span>Draft artifact</span>
                <select
                  value={activeArtifactPreview?.name ?? activeArtifact}
                  onChange={(event) => setActiveArtifact(event.target.value)}
                >
                  {artifacts.artifacts.map((artifact) => (
                    <option key={artifact.name} value={artifact.name}>
                      {labelFor("artifacts", artifact.name)}
                    </option>
                  ))}
                </select>
              </label>
              <p className="reviewNotice">
                Draft-only output. A qualified reviewer must verify facts, source status and legal route before reliance.
              </p>
              {dossier ? (
                <div className="dossierSummary">
                  <strong>Review dossier ready</strong>
                  <span>
                    {dossier.source_manifest.length} sources, {dossier.obligation_graph.length} obligations, {dossier.open_questions.length} open questions
                  </span>
                  <small>{dossier.next_actions[0] ?? "Legal reviewer to approve the dossier before reliance."}</small>
                </div>
              ) : null}
              <pre role="group" aria-label="Artifact preview" tabIndex={0}>
                {activeArtifactPreview?.content ?? "No artifact preview available."}
              </pre>
            </>
          ) : (
            <p className="emptyState">
              Run a classification to preview draft artifacts. Nothing here is a final legal assessment.
            </p>
          )}
        </section>
      </div>
      {printable ? <PrintableArtifact doc={printable} /> : null}
    </main>
  );
}

function SystemInventoryPanel({ inventory }: { inventory: AISystemInventory }) {
  return (
    <section className="panel inventoryTrackerPanel" aria-labelledby="system-inventory-heading">
      <div className="panelHeader">
        <div>
          <h2 id="system-inventory-heading">AI Systems Inventory</h2>
          <p>
            {inventory.systems.length} profiles, {inventory.sourceRefs.length} source refs, {inventory.evidenceArtifacts.length} draft artifacts
          </p>
        </div>
        <StatusPill label={formatLabel(inventory.reviewStatus)} tone={reviewTone(inventory.reviewStatus)} />
      </div>
      <div className="tableWrap" role="group" aria-labelledby="system-inventory-heading" tabIndex={0}>
        <table>
          <thead>
            <tr>
              <th>System</th>
              <th>Role</th>
              <th>Risk tier</th>
              <th>Disposition</th>
              <th>Sources</th>
              <th>Open facts</th>
              <th>Obligations</th>
              <th>Draft artifacts</th>
              <th>Review</th>
              <th>Next action</th>
            </tr>
          </thead>
          <tbody>
            {inventory.systems.map((system) => (
              <tr key={system.system_id}>
                <td>
                  <strong>{system.name}</strong>
                  <small>{system.system_id}</small>
                </td>
                <td>{formatLabel(system.role)}</td>
                <td>{riskLabel(system.risk_tier)}</td>
                <td>{labelFor("disposition", system.disposition)}</td>
                <td>{formatLabel(system.source_manifest_status)}</td>
                <td>{system.open_facts.length ? system.open_facts.length : "none"}</td>
                <td>{system.obligations.length}</td>
                <td>{system.draft_artifacts.length}</td>
                <td>
                  <StatusPill label={formatLabel(system.review_status)} tone={reviewTone(system.review_status)} />
                </td>
                <td>{system.next_action}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="reviewNotice">
        {inventory.schema ?? inventory.schema_id}, {inventory.sourceMode}, generated {inventory.generatedAt}
      </p>
      <div className="reviewTableHeader">
        <div>
          <h3 id="inventory-controls-heading">System Inventory Controls</h3>
          <p>{inventory.reviewTable.inventoryControls.reviewNotice}</p>
        </div>
        <StatusPill
          label={
            inventory.reviewTable.inventoryControls.externalActionAllowed
              ? "external allowed"
              : "external blocked"
          }
          tone={inventory.reviewTable.inventoryControls.externalActionAllowed ? "success" : "danger"}
        />
      </div>
      <div className="riskMap">
        <div>
          <span>Schema</span>
          <strong>
            {inventory.reviewTable.inventoryControls.schema ??
              inventory.reviewTable.inventoryControls.schema_id}
          </strong>
        </div>
        <div>
          <span>Skills</span>
          <strong>{inventory.reviewTable.inventoryControls.skills.length}</strong>
        </div>
        <div>
          <span>Trusted citations</span>
          <strong>
            {inventory.reviewTable.inventoryControls.trustedSources.verifiedCitations}/
            {inventory.reviewTable.inventoryControls.trustedSources.totalCitations}
          </strong>
        </div>
        <div>
          <span>Draft package</span>
          <strong>
            {formatLabel(String(inventory.reviewTable.inventoryControls.wordExportPackage.status))}
          </strong>
        </div>
      </div>
      <div className="controlGrid">
        <div className="tableWrap" role="group" aria-labelledby="inventory-controls-heading inventory-layers-caption" tabIndex={0}>
          <table>
            <caption id="inventory-layers-caption" className="visuallyHidden">
              Layers
            </caption>
            <thead>
              <tr>
                <th>Layer</th>
                <th>Status</th>
                <th>Evidence</th>
                <th>Gate</th>
              </tr>
            </thead>
            <tbody>
              {inventory.reviewTable.inventoryControls.reviewLayers.map((layer) => (
                <tr key={layer.key}>
                  <td>{layer.label}</td>
                  <td>
                    <StatusPill label={formatLabel(layer.status)} tone={reviewTone(layer.status)} />
                  </td>
                  <td>{layer.evidence}</td>
                  <td>{layer.gate}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="tableWrap" role="group" aria-labelledby="inventory-controls-heading inventory-skills-caption" tabIndex={0}>
          <table>
            <caption id="inventory-skills-caption" className="visuallyHidden">
              Skills
            </caption>
            <thead>
              <tr>
                <th>Skill</th>
                <th>Objective</th>
                <th>Review gate</th>
              </tr>
            </thead>
            <tbody>
              {inventory.reviewTable.inventoryControls.skills.map((skill) => (
                <tr key={skill.id}>
                  <td>{skill.label}</td>
                  <td>{skill.objective}</td>
                  <td>{skill.reviewGate}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <div className="reviewTableHeader">
        <div>
          <h3 id="review-table-heading">System Review Table</h3>
          <p>
            {inventory.reviewTable.summary.rows} rows, {inventory.reviewTable.summary.review_required} requiring review, {inventory.reviewTable.summary.blocked} blocked
          </p>
        </div>
        <StatusPill
          label={formatLabel(inventory.reviewTable.summary.blocked ? "blocked" : inventory.reviewStatus)}
          tone={inventory.reviewTable.summary.blocked ? "danger" : reviewTone(inventory.reviewStatus)}
        />
      </div>
      <div className="riskMap">
        <div>
          <span>Cell tasks</span>
          <strong>{inventory.reviewTable.reviewTableScale.estimatedCellTasks}</strong>
        </div>
        <div>
          <span>Columns</span>
          <strong>{inventory.reviewTable.reviewTableScale.columnCount}</strong>
        </div>
        <div title="A design figure from the inventory model. Nothing enforces it.">
          <span>Document design target</span>
          <strong>{inventory.reviewTable.reviewTableScale.maxVaultDocuments}</strong>
        </div>
        <div>
          <span>Reset</span>
          <strong>{inventory.reviewTable.reviewTableScale.rowCount} rows</strong>
        </div>
      </div>
      <p className="reviewNotice">
        {inventory.reviewTable.reviewTableScale.resetStrategy}{" "}
        {inventory.reviewTable.reviewTableScale.needleInHaystackStrategy}
      </p>
      <div className="tableWrap" role="group" aria-labelledby="review-table-heading" tabIndex={0}>
        <table>
          <thead>
            <tr>
              <th>System</th>
              <th>Factor</th>
              <th>Classifier value</th>
              <th>Sources</th>
              <th>Pinpoint</th>
              <th>Obligations</th>
              <th>Artifacts</th>
              <th>Cell</th>
              <th>Review</th>
              <th>Next action</th>
            </tr>
          </thead>
          <tbody>
            {inventory.reviewTable.rows.slice(0, 12).map((row) => (
              <tr key={row.row_id}>
                <td>
                  <strong>{row.system_name}</strong>
                  <small>{row.system_id}</small>
                </td>
                <td>{row.factor_label}</td>
                <td>{formatLabel(row.classifier_value)}</td>
                <td>{formatLabel(row.source_status)}</td>
                <td>
                  {row.pinpoint_citations.length ? (
                    <>
                      <strong>{row.pinpoint_citations[0].support_ref}</strong>
                      <small>
                        {row.pinpoint_citations[0].citation_label},{" "}
                        {formatLabel(row.pinpoint_citations[0].source_class)},{" "}
                        {formatLabel(row.pinpoint_citations[0].legal_status_class)},{" "}
                        {row.pinpoint_citations[0].verified ? "verified" : "review required"}
                      </small>
                    </>
                  ) : (
                    "none"
                  )}
                </td>
                <td>{row.obligation_refs.length}</td>
                <td>{row.draft_artifacts.length}</td>
                <td>
                  <StatusPill label={formatLabel(row.cell_status)} tone={reviewTone(row.cell_status)} />
                </td>
                <td>
                  <StatusPill label={formatLabel(row.review_status)} tone={reviewTone(row.review_status)} />
                  <small>{row.reviewer_notes.length ? `${row.reviewer_notes.length} notes` : "no notes"}</small>
                </td>
                <td>{row.next_action}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="reviewTableHeader">
        <div>
          <h3 id="control-profile-heading">Review Control Profile</h3>
          <p>{inventory.reviewTable.controlProfile.routeSummary}</p>
        </div>
        <StatusPill
          label={inventory.reviewTable.controlProfile.externalActionAllowed ? "external allowed" : "external blocked"}
          tone={inventory.reviewTable.controlProfile.externalActionAllowed ? "success" : "danger"}
        />
      </div>
      <div className="controlGrid">
        <div className="tableWrap" role="group" aria-labelledby="control-profile-heading control-routes-caption" tabIndex={0}>
          <table>
            <caption id="control-routes-caption" className="visuallyHidden">
              Routes
            </caption>
            <thead>
              <tr>
                <th>Route</th>
                <th>Mode</th>
                <th>Status</th>
                <th>Gate</th>
              </tr>
            </thead>
            <tbody>
              {inventory.reviewTable.controlProfile.workflowRoutes.map((route) => (
                <tr key={route.key}>
                  <td>{route.label}</td>
                  <td>{formatLabel(route.route)}</td>
                  <td>
                    <StatusPill label={formatLabel(route.status)} tone={reviewTone(route.status)} />
                  </td>
                  <td>{route.gate}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="tableWrap" role="group" aria-labelledby="control-profile-heading control-connectors-caption" tabIndex={0}>
          <table>
            <caption id="control-connectors-caption" className="visuallyHidden">
              Connectors
            </caption>
            <thead>
              <tr>
                <th>Connector</th>
                <th>Status</th>
                <th>Scope</th>
                <th>Gate</th>
              </tr>
            </thead>
            <tbody>
              {inventory.reviewTable.controlProfile.sourceConnectors.map((connector) => (
                <tr key={connector.key}>
                  <td>{connector.label}</td>
                  <td>
                    <StatusPill label={formatLabel(connector.status)} tone={reviewTone(connector.status)} />
                  </td>
                  <td>{connector.scope}</td>
                  <td>{connector.gate}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <p className="reviewNotice">{inventory.reviewTable.controlProfile.contextWindowStrategy}</p>
      <div className="promptBrief">
        <div>
          <small>{inventory.reviewTable.promptBrief.schema ?? inventory.reviewTable.promptBrief.schema_id}</small>
          <h3>Prompt Improvement Brief</h3>
          <p>{inventory.reviewTable.promptBrief.objective}</p>
        </div>
        <dl>
          <div>
            <dt>Actor</dt>
            <dd>{inventory.reviewTable.promptBrief.actor}</dd>
          </div>
          <div>
            <dt>Sources</dt>
            <dd>{inventory.reviewTable.promptBrief.sourceHierarchy.join(" · ")}</dd>
          </div>
          <div>
            <dt>Review gate</dt>
            <dd>{inventory.reviewTable.promptBrief.reviewGate}</dd>
          </div>
          <div>
            <dt>Guided inputs</dt>
            <dd>{inventory.reviewTable.promptBrief.guidedInputs.map((input) => input.label).join(" · ")}</dd>
          </div>
        </dl>
        <pre role="group" aria-label="Suggested prompt" tabIndex={0}>
          {inventory.reviewTable.promptBrief.suggestedPrompt}
        </pre>
      </div>
      <p className="reviewNotice">{inventory.reviewTable.reviewNotice}</p>
    </section>
  );
}

function RiskMap({ report }: { report: ClassificationReport | null }) {
  const lanes = [
    { label: "Scope", value: report?.scope.status ?? "pending" },
    { label: "Risk", value: report ? riskLabel(report.risk_tier) : "pending" },
    { label: "GPAI", value: report?.is_gpai ? "yes" : "no" },
    { label: "Questions", value: String(report?.open_questions.length ?? 0) },
  ];
  return (
    <div className="riskMap">
      {lanes.map((lane) => (
        <div key={lane.label}>
          <span>{lane.label}</span>
          <strong>{formatLabel(lane.value)}</strong>
        </div>
      ))}
    </div>
  );
}

function TextField({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="field">
      <span>{label}</span>
      <input value={value} onChange={(event) => onChange(event.target.value)} />
    </label>
  );
}

function NumberField({
  label,
  value,
  onChange,
}: {
  label: string;
  value: number | null;
  onChange: (value: number | null) => void;
}) {
  return (
    <label className="field">
      <span>{label}</span>
      <input
        inputMode="numeric"
        type="number"
        value={value ?? ""}
        onChange={(event) => {
          onChange(event.target.value ? Number(event.target.value) : null);
        }}
      />
    </label>
  );
}

function Toggle({
  label,
  checked,
  onChange,
}: {
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}) {
  return (
    <label className="toggleLine">
      <input type="checkbox" checked={checked} onChange={(event) => onChange(event.target.checked)} />
      <span>{label}</span>
    </label>
  );
}

function MultiCheck({
  label,
  namespace,
  options,
  selected,
  onToggle,
}: {
  label: string;
  namespace: LabelNamespace;
  options: string[];
  selected: string[];
  onToggle: (value: string) => void;
}) {
  return (
    <div className="multiCheck">
      <span>{label}</span>
      <div>
        {options.length ? (
          options.map((option) => (
            <label key={option}>
              <input
                type="checkbox"
                checked={selected.includes(option)}
                onChange={() => onToggle(option)}
              />
              <span>{labelFor(namespace, option)}</span>
            </label>
          ))
        ) : (
          <small>No options loaded.</small>
        )}
      </div>
    </div>
  );
}

async function fetchJson<T>(url: string): Promise<T> {
  const response = await fetch(url);
  return readJsonResponse<T>(response);
}

async function postJson<T>(url: string, payload: unknown): Promise<T> {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return readJsonResponse<T>(response);
}

async function readJsonResponse<T>(response: Response): Promise<T> {
  const data = (await response.json()) as T & { error?: string };
  if (!response.ok) {
    throw new Error(data.error ?? response.statusText);
  }
  return data;
}

function cleanProfile(profile: SystemProfile): SystemProfile {
  return {
    ...profile,
    roles: profile.roles.length ? profile.roles : ["provider"],
    annex_iii_area: profile.annex_iii_area || null,
    annex_i_section: profile.annex_i_section || null,
    enterprise_size: profile.enterprise_size || null,
    placing_on_market_date: normalizeOptional(profile.placing_on_market_date),
    putting_into_service_date: normalizeOptional(profile.putting_into_service_date),
    gpai_model_placing_on_market_date: normalizeOptional(profile.gpai_model_placing_on_market_date),
    assessment_date: normalizeOptional(profile.assessment_date ?? null),
    derogation: { ...profile.derogation },
  };
}

function normalizeOptional(value: string | null): string | null {
  if (!value || !value.trim()) {
    return null;
  }
  return value.trim();
}

function cloneProfile(profile: SystemProfile): SystemProfile {
  return JSON.parse(JSON.stringify(profile)) as SystemProfile;
}

function safeFilename(value: string) {
  return value
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "") || "ai-system";
}

function artifactResponseFromDossier(dossier: ReviewDossier): ArtifactResponse {
  return {
    system: dossier.system,
    review_status: dossier.review_status,
    artifacts: dossier.artifacts,
    source_manifest: dossier.source_manifest,
  };
}

function riskLabel(value: string) {
  return labelFor("risk_tier", value);
}

function riskTone(value?: string) {
  if (value === "prohibited") {
    return "danger";
  }
  if (value === "high_risk") {
    return "warning";
  }
  if (value === "outside_scope") {
    return "neutral";
  }
  if (value === "limited_risk") {
    return "info";
  }
  return "success";
}

function reviewTone(value?: string) {
  if (value === "blocked") {
    return "danger";
  }
  if (value === "review_required") {
    return "warning";
  }
  return "success";
}
