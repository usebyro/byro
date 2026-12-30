"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { useSelector } from "react-redux";
import { HugeiconsIcon } from "@hugeicons/react";
import {
  Camera01Icon,
  Location01Icon,
  ArrowLeft01Icon,
  Add01Icon,
  Delete01Icon,
  Edit01Icon,
  DragDropVerticalIcon,
} from "@hugeicons/core-free-icons";
import { describeTicketLimits } from "@/lib/ticketLimits";
import { trackCreateEvent } from "@/lib/analytics";
import API from "../../services/api";
import useFeeInfo from "@/lib/useFeeInfo";
import RichTextEditor from "./RichTextEditor";
import CoverCropModal from "./CoverCropModal";
import { REPEAT_COUNTS, repeatDates, repeatLabel, repeatOptions } from "@/lib/repeatDates";

/* ── Category options ── */
/* Each category keeps its own accent when selected (a chip tints toward its
 * own color) rather than every category sharing one generic selection ring. */
const CATEGORIES = [
  {
    id: "entertainment",
    label: "Concerts",
    accent: "#9333ea",
    tint: "#f5ebfe",
    icon: (
      <>
        <path d="M9 18V5l12-2v13" />
        <circle cx="6" cy="18" r="3" />
        <circle cx="18" cy="16" r="3" />
      </>
    ),
  },
  {
    id: "fitness",
    label: "Sports",
    accent: "#ea580c",
    tint: "#fef1e6",
    icon: (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="M4.9 4.9l4.2 4.2M14.8 14.8l4.2 4.2M4.9 19.1l4.2-4.2M14.8 9.2l4.2-4.2" />
      </>
    ),
  },
  {
    id: "nightlife",
    label: "Nightlife",
    accent: "#e11d48",
    tint: "#fdecef",
    icon: (
      <path d="M20 9.5A7.5 7.5 0 0 1 12.5 17a7.5 7.5 0 0 1-3.5-.85L4 18l1.85-5A7.5 7.5 0 0 1 5 9.5 7.5 7.5 0 0 1 12.5 2h.4A7.6 7.6 0 0 1 20 9.5z" />
    ),
  },
  {
    id: "art_culture",
    label: "Art & Culture",
    accent: "#a21caf",
    tint: "#fbeafe",
    icon: (
      <>
        <path d="M12 2a10 10 0 1 0 0 20c1.1 0 2-.9 2-2 0-.5-.2-1-.5-1.3-.3-.4-.5-.8-.5-1.3 0-1.1.9-2 2-2h2.4c2 0 3.6-1.6 3.6-3.6C21 6.6 17 2 12 2Z" />
        <circle cx="7.5" cy="11.5" r="1" fill="currentColor" stroke="none" />
        <circle cx="10.5" cy="7.5" r="1" fill="currentColor" stroke="none" />
        <circle cx="15" cy="8" r="1" fill="currentColor" stroke="none" />
      </>
    ),
  },
  {
    id: "conference",
    label: "Conferences",
    accent: "#0d9488",
    tint: "#e8f7f5",
    icon: (
      <>
        <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z" />
        <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
        <line x1="12" y1="19" x2="12" y2="22" />
      </>
    ),
  },
  {
    id: "web3_crypto",
    label: "Web3 & Crypto",
    accent: "#0891b2",
    tint: "#e6f6f9",
    icon: (
      <>
        <polygon points="12 2 21 7 21 17 12 22 3 17 3 7" />
        <line x1="12" y1="12" x2="12" y2="22" />
        <line x1="12" y1="12" x2="21" y2="7" />
        <line x1="12" y1="12" x2="3" y2="7" />
      </>
    ),
  },
  {
    id: "technology",
    label: "Technology",
    accent: "#4f46e5",
    tint: "#edecfd",
    icon: (
      <>
        <rect x="6" y="6" width="12" height="12" rx="2" />
        <line x1="9" y1="2" x2="9" y2="6" />
        <line x1="15" y1="2" x2="15" y2="6" />
        <line x1="9" y1="18" x2="9" y2="22" />
        <line x1="15" y1="18" x2="15" y2="22" />
        <line x1="2" y1="9" x2="6" y2="9" />
        <line x1="2" y1="15" x2="6" y2="15" />
        <line x1="18" y1="9" x2="22" y2="9" />
        <line x1="18" y1="15" x2="22" y2="15" />
      </>
    ),
  },
  {
    id: "other",
    label: "Other",
    accent: "#4b5563",
    tint: "#f0f1f3",
    icon: (
      <>
        <circle cx="5" cy="12" r="1.4" fill="currentColor" stroke="none" />
        <circle cx="12" cy="12" r="1.4" fill="currentColor" stroke="none" />
        <circle cx="19" cy="12" r="1.4" fill="currentColor" stroke="none" />
      </>
    ),
  },
];

const fmt = (n) =>
  new Intl.NumberFormat("en-NG", { style: "currency", currency: "NGN", minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(n);

const convertTo24Hour = (t) => (!t ? "00:00:00" : `${t}:00`);

const formatDisplayDate = (dateStr) => {
  if (!dateStr) return null;
  const d = new Date(dateStr + "T00:00:00");
  return {
    main: d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" }),
    day: d.toLocaleDateString("en-US", { weekday: "long" }),
  };
};

const formatDisplayTime = (timeStr) => {
  if (!timeStr) return null;
  const [h, m] = timeStr.split(":").map(Number);
  const ampm = h >= 12 ? "PM" : "AM";
  const hour = h % 12 || 12;
  return `${hour}:${String(m).padStart(2, "0")} ${ampm}`;
};

const formatDateForServer = (d) => {
  if (!d?.trim()) { toast.error("Event date is required"); return null; }
  if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) { toast.error("Pick a date from the calendar"); return null; }
  return d;
};

/* ── Attendee questions ──
   The form offers three kinds. "Multiple choice" is stored as a single-answer
   choice, or as a pick-several (checkbox) when "Allow several" is on. */
const QUESTION_KINDS = [
  { id: "choice", label: "Multiple choice" },
  { id: "yesno", label: "Yes or no" },
  { id: "textarea", label: "Long answer" },
];
const QUESTION_SUGGESTIONS = [
  { question: "Any dietary needs?", kind: "choice", options: ["None", "Vegetarian", "Vegan", "Allergies"] },
  { question: "Is this your first time at one of our events?", kind: "yesno", options: [] },
  { question: "Anything we should know?", kind: "textarea", options: [] },
];
let questionKey = 0;
const newQuestion = (over = {}) => ({
  key: `q_${++questionKey}`, id: null, question: "", kind: "choice", several: false,
  options: ["", ""], required: false, ...over,
});
const questionFromServer = (q) => ({
  key: `q_${++questionKey}`,
  id: q.id,
  question: q.question,
  kind: q.question_type === "yesno" ? "yesno" : q.question_type === "textarea" ? "textarea" : "choice",
  several: q.question_type === "checkbox",
  options: q.question_type === "yesno" || q.question_type === "textarea" || q.question_type === "text" ? ["", ""] : q.options,
  required: q.required,
});
const questionToServer = (q) => ({
  ...(q.id ? { id: q.id } : {}),
  question: q.question.trim(),
  question_type: q.kind === "choice" ? (q.several ? "checkbox" : "radio") : q.kind,
  options: q.kind === "choice" ? q.options.map((o) => o.trim()).filter(Boolean) : [],
  required: q.required,
});

/* ── Default tiers ── */
const DEFAULT_TIERS = [];

export default function EventCreationForm({ editSlug = null, initialData = null, embedded = false }) {
  const feeInfo = useFeeInfo();
  const router = useRouter();
  const wasDraft = Boolean(initialData?.is_draft);
  // A live event can't be turned back into a draft (it may already have sold tickets).
  const canSaveDraft = !editSlug || wasDraft;
  const { token } = useSelector((state) => state.auth);
  const fileInputRef = useRef(null);
  const venueTimerRef = useRef(null);

  /* form state */
  const [eventName, setEventName] = useState("");
  const categories = CATEGORIES;
  const [category, setCategory] = useState("entertainment");
  const [description, setDescription] = useState("");
  const [date, setDate] = useState("");
  const [timeFrom, setTimeFrom] = useState("");
  const [timeTo, setTimeTo] = useState("");
  const [venue, setVenue] = useState("");
  const [virtualLink, setVirtualLink] = useState("");
  const [addressPrivate, setAddressPrivate] = useState(false);
  const [where, setWhere] = useState("inperson"); // inperson | online | both
  // Repeating (new events only): the rule, how many dates, and the dates the organiser skipped.
  const [repeatRule, setRepeatRule] = useState("none");
  const [repeatCount, setRepeatCount] = useState(8);
  const [skipped, setSkipped] = useState([]);
  const [repeatOpen, setRepeatOpen] = useState(false);
  const repeatOccurrences = repeatDates(date, repeatRule, repeatCount);
  const inPerson = where !== "online";
  const online = where !== "inperson";
  const [eventVisibility, setEventVisibility] = useState(true);
  const [showRemainingCount, setShowRemainingCount] = useState(false);
  const [ticketsTransferable, setTicketsTransferable] = useState(false);
  const [passFeeToAttendee, setPassFeeToAttendee] = useState(true);
  const [capacity, setCapacity] = useState(""); // overall seats for the event; empty = unlimited
  const [maxPerPerson, setMaxPerPerson] = useState("5"); // most tickets one buyer can get in one order

  /* venue autocomplete */
  const [venueCoords, setVenueCoords] = useState(null);
  const [venueSuggestions, setVenueSuggestions] = useState([]);
  const [showSuggestions, setShowSuggestions] = useState(false);

  /* image */
  const [eventImage, setEventImage] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [isImageLoading, setIsImageLoading] = useState(false);
  const [cropSrc, setCropSrc] = useState(null); // picked image waiting to be framed
  const [cropName, setCropName] = useState("");

  /* ticket tiers (UI only — we submit the first tier's price to the API) */
  const [questions, setQuestions] = useState([]);
  const [collectPhone, setCollectPhone] = useState(false); // off unless the organiser adds it
  const [originalQuestions, setOriginalQuestions] = useState("[]"); // JSON snapshot of the saved list, to skip no-op saves
  const [tiers, setTiers] = useState(DEFAULT_TIERS);
  const [originalTiers, setOriginalTiers] = useState([]); // snapshot of saved tiers, for edit diffing
  const [editingTierId, setEditingTierId] = useState(null);
  const [confirmDeleteTierId, setConfirmDeleteTierId] = useState(null);
  const [editTierData, setEditTierData] = useState({});

  /* submission */
  const [isSubmitting, setIsSubmitting] = useState(false);

  /* The floating support chat would sit on top of the Publish button on phones */
  useEffect(() => {
    if (typeof window === "undefined" || !window.matchMedia("(max-width: 767px)").matches) return;
    const tawk = () => window.Tawk_API;
    tawk()?.hideWidget?.();
    const previous = tawk()?.onLoad;
    if (tawk()) tawk().onLoad = () => { previous?.(); tawk()?.hideWidget?.(); };
    return () => { tawk()?.showWidget?.(); };
  }, []);

  /* which cards are expanded (Settings starts collapsed: the defaults suit most events) */
  const [open, setOpen] = useState({ details: true, date: false, tiers: false, questions: false, cover: true, settings: false });
  const toggle = (key) => setOpen((o) => ({ ...o, [key]: !o[key] }));
  /* The three numbered steps work as an accordion: opening one closes the others */
  const toggleStep = (key) => setOpen((o) => ({ ...o, details: false, date: false, tiers: false, questions: false, [key]: !o[key] }));

  /* what "Ready to publish" counts */
  const checklist = [
    { label: "Name your event", done: Boolean(eventName.trim()) },
    { label: "Pick a date and start time", done: Boolean(date && timeFrom) },
    { label: where === "online" ? "Add the joining link" : "Add a venue", done: where === "online" ? Boolean(virtualLink.trim()) : where === "both" ? Boolean(virtualLink.trim()) : Boolean(venue.trim()) },
    { label: "Add a ticket type", done: tiers.length > 0 },
    { label: "Upload a cover image", done: Boolean(imagePreview) },
  ];
  const doneCount = checklist.filter((c) => c.done).length;
  const nextTodo = checklist.find((c) => !c.done);

  /* pre-fill when editing */
  useEffect(() => {
    if (!initialData) return;
    const d = initialData;
    setEventName(d.name || "");
    setDate(d.day || "");
    setTimeFrom(d.time_from ? d.time_from.slice(0, 5) : "");
    setTimeTo(d.time_to && d.time_to !== d.time_from ? d.time_to.slice(0, 5) : "");
    setVenue(d.location || "");
    setVirtualLink(d.virtual_link || "");
    setAddressPrivate(Boolean(d.address_private));
    setWhere(d.virtual_link ? (d.location ? "both" : "online") : "inperson");
    setDescription(d.description || "");
    setTicketsTransferable(d.transferable || false);
    setShowRemainingCount(d.show_remaining_count || false);
    setCollectPhone(Boolean(d.collect_phone));
    setPassFeeToAttendee(d.pass_fee_to_attendee !== undefined ? d.pass_fee_to_attendee : true);
    setCategory(d.category || "entertainment");
    setEventVisibility(d.visibility === "public");
    setCapacity(d.capacity != null ? String(d.capacity) : "");
    setMaxPerPerson(String(d.max_tickets_per_person ?? 5));
    if (d.event_image_url || d.event_image) {
      const base = (process.env.NEXT_PUBLIC_API_URL || "https://byro-production.up.railway.app").replace(/\/api\/?$/, "");
      const imgUrl = d.event_image_url || (d.event_image?.startsWith("http") ? d.event_image : `${base}${d.event_image}`);
      setImagePreview(imgUrl);
    }
  }, [initialData]);

  /* Load existing attendee questions when editing */
  useEffect(() => {
    if (!editSlug) return;
    API.getFormQuestions(editSlug)
      .then((data) => {
        if (!Array.isArray(data)) return;
        const mapped = data.map(questionFromServer);
        setQuestions(mapped);
        setOriginalQuestions(JSON.stringify(mapped.map(questionToServer)));
      })
      .catch(() => {});
  }, [editSlug]);

  const updateQuestion = (key, patch) => setQuestions((list) => list.map((q) => (q.key === key ? { ...q, ...patch } : q)));
  const removeQuestion = (key) => setQuestions((list) => list.filter((q) => q.key !== key));

  /* Load existing tiers when editing */
  useEffect(() => {
    if (!editSlug) return;
    API.getEventTiers(editSlug)
      .then((data) => {
        if (Array.isArray(data) && data.length > 0) {
          const mapped = data.map((t) => ({
            id: t.id, // real numeric backend ID — won't match "tier_" filter, so won't be re-POSTed
            name: t.name,
            price: t.price != null && t.price !== "" ? String(parseFloat(t.price)) : "",
            available: t.capacity != null ? String(t.capacity) : "Unlimited",
            admits: t.admits_count != null ? String(t.admits_count) : "1",
            perPerson: t.max_tickets_per_person != null ? String(t.max_tickets_per_person) : "Unlimited",
            minPerPerson: String(t.min_tickets_per_person ?? 1),
            description: t.description || "",
          }));
          setTiers(mapped);
          // Deep-copy snapshot so we can diff for PATCH/DELETE on save
          setOriginalTiers(mapped.map((t) => ({ ...t })));
        }
      })
      .catch(() => {}); // silently fail — form still works without pre-loaded tiers
  }, [editSlug]);

  const handleImageChange = useCallback((e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (!file.type.startsWith("image/")) { toast.error("Upload an image file"); return; }
    if (file.size > 5 * 1024 * 1024) { toast.error("Image must be under 5MB"); return; }
    setIsImageLoading(true);
    const reader = new FileReader();
    reader.onloadend = () => { setCropName(file.name); setCropSrc(reader.result); setIsImageLoading(false); };
    reader.readAsDataURL(file);
    e.target.value = ""; // so picking the same file again still fires
  }, []);

  /* Tier editing helpers */
  const startEditTier = (tier) => {
    setEditingTierId(tier.id);
    setEditTierData({ name: tier.name, available: tier.available, price: tier.price, admits: tier.admits ?? "1", perPerson: tier.perPerson ?? "5", minPerPerson: tier.minPerPerson ?? "1", description: tier.description ?? "" });
  };

  const saveEditTier = () => {
    setTiers(prev => prev.map(t => t.id === editingTierId ? { ...t, ...editTierData } : t));
    setEditingTierId(null);
  };

  const deleteTier = (id) => {
    setTiers(prev => prev.filter(t => t.id !== id));
  };

  const addTier = () => {
    const newId = `tier_${Date.now()}`;
    setTiers(prev => [...prev, { id: newId, name: "General admission", available: "Unlimited", price: "", admits: "1", perPerson: "5", minPerPerson: "1", description: "" }]);
    setEditingTierId(newId);
    setEditTierData({ name: "General admission", available: "Unlimited", price: "", admits: "1", perPerson: "5", minPerPerson: "1", description: "" });
  };

  const handleVenueChange = useCallback((val) => {
    setVenue(val);
    setVenueCoords(null);
    if (venueTimerRef.current) clearTimeout(venueTimerRef.current);
    if (!val.trim() || val.length < 3) {
      setVenueSuggestions([]);
      setShowSuggestions(false);
      return;
    }
    venueTimerRef.current = setTimeout(async () => {
      try {
        const res = await fetch(
          `https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(val)}&limit=5`,
          { headers: { "Accept-Language": "en" } }
        );
        const data = await res.json();
        setVenueSuggestions(data);
        setShowSuggestions(data.length > 0);
      } catch {
        setVenueSuggestions([]);
      }
    }, 600);
  }, []);

  /* Submit */
  // Tiers that add up to more than the total can't all be sold: say so.
  const tierCapNumbers = tiers.map((t) => parseInt(String(t.available).replace(/,/g, ""), 10));
  const tierAllocationTotal = tierCapNumbers.every((n) => !Number.isNaN(n)) ? tierCapNumbers.reduce((a, b) => a + b, 0) : null;
  const totalCapacityNumber = capacity.trim() ? parseInt(capacity, 10) : null;
  const tierAllocationWarning =
    tiers.length > 0 && totalCapacityNumber && tierAllocationTotal !== null && tierAllocationTotal > totalCapacityNumber
      ? `Your tiers add up to ${tierAllocationTotal} tickets, but total capacity is ${totalCapacityNumber}. Sales stop at ${totalCapacityNumber}.`
      : "";

  const handleSubmit = async (isDraft = false) => {
    if (capacity.trim() && !/^[1-9]\d*$/.test(capacity.trim())) {
      toast.error("Use a whole number", { description: "Capacity must be 1 or more, or empty for no limit." });
      setOpen((o) => ({ ...o, tiers: true }));
      return;
    }
    // Required fields live in these two cards: never validate behind a collapsed one.
    setOpen((o) => ({ ...o, details: true, date: true }));
    if (!eventName.trim()) { toast.error("Event name is required"); return; }
    if (!date.trim()) { toast.error("Event date is required"); return; }
    if (!timeFrom) { toast.error("Start time is required"); return; }
    if (where === "inperson" && !venue.trim()) { toast.error("Add a venue"); return; }
    if (where !== "inperson" && !virtualLink.trim()) { toast.error("Add the joining link"); return; }

    const formattedDate = formatDateForServer(date);
    if (!formattedDate) return;

    for (const q of questions) {
      const filled = q.options.map((o) => o.trim()).filter(Boolean);
      if (!q.question.trim() || (q.kind === "choice" && filled.length < 2)) {
        setOpen((o) => ({ ...o, details: false, date: false, tiers: false, questions: true }));
        if (!q.question.trim()) toast.error("Question missing", { description: "Write each attendee question, or remove the empty one." });
        else toast.error("Add two choices", { description: `"${q.question.trim()}" needs at least two choices.` });
        return;
      }
    }

    /* Set auth token */
    if (token) {
      API.setAuthToken(token);
    } else {
      let stored = localStorage.getItem("authToken");
      if (!stored) { try { const raw = localStorage.getItem("token"); stored = raw ? JSON.parse(raw) : null; } catch { stored = null; } }
      if (stored) API.setAuthToken(stored);
      else { toast.error("Log in to continue", { description: "You need an account to create an event." }); return; }
    }

    /* Derive ticket_price from first tier */
    const firstTierPrice = tiers[0]?.price;
    const ticketPrice = firstTierPrice && !isNaN(parseFloat(firstTierPrice)) ? String(parseFloat(firstTierPrice)) : "0.00";

    const formData = new FormData();
    const fields = {
      name: eventName,
      day: formattedDate,
      time_from: convertTo24Hour(timeFrom),
      time_to: convertTo24Hour(timeTo || timeFrom), // no end time given: same as the start
      ticket_price: ticketPrice,
      transferable: ticketsTransferable.toString(),
      show_remaining_count: showRemainingCount.toString(),
      collect_phone: collectPhone.toString(),
      pass_fee_to_attendee: passFeeToAttendee.toString(),
      visibility: eventVisibility ? "public" : "private",
      is_draft: isDraft.toString(),
      category,
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || "GMT+01:00",
    };
    if (inPerson && venue) fields.location = venue;
    fields.address_private = String(addressPrivate);
    if (online && virtualLink) fields.virtual_link = virtualLink;
    if (description) fields.description = description;
    fields.capacity = capacity.trim(); // empty clears the limit
    fields.max_tickets_per_person = maxPerPerson;

    Object.entries(fields).forEach(([k, v]) => formData.append(k, v));
    if (eventImage instanceof File) formData.append("event_image", eventImage);

    const parseCapacity = (val) => {
      if (!val || val === "Unlimited") return null;
      const n = parseInt(String(val).replace(/,/g, ""), 10);
      return isNaN(n) ? null : n;
    };

    // "Unlimited" (or empty) means no per-order limit for the tier.
    const parsePerPerson = (val) => {
      const n = parseInt(String(val ?? ""), 10);
      return isNaN(n) ? null : Math.min(10, Math.max(1, n));
    };

    // The minimum can never be above the maximum (or below 1).
    const parseMin = (val, max) => {
      const n = parseInt(String(val ?? "1"), 10);
      const min = isNaN(n) ? 1 : Math.min(10, Math.max(1, n));
      const cap = parsePerPerson(max);
      return cap === null ? min : Math.min(min, cap);
    };

    const parseAdmits = (val) => {
      const n = parseInt(String(val ?? "1"), 10);
      return isNaN(n) || n < 1 ? 1 : n;
    };

    const tierPayload = (tier, idx) => ({
      name: tier.name,
      description: (tier.description || "").trim(),
      price: parseFloat(tier.price) || 0,
      capacity: parseCapacity(tier.available),
      admits_count: parseAdmits(tier.admits),
      max_tickets_per_person: parsePerPerson(tier.perPerson),
      min_tickets_per_person: parseMin(tier.minPerPerson, tier.perPerson),
      order: idx,
    });

    try {
      setIsSubmitting(true);
      const response = editSlug
        ? await API.updateEvent(editSlug, formData)
        : await API.createEvent(formData);

      if (response) {
        const slug = editSlug || response.slug;

        let tierOps;
        if (editSlug) {
          // Diff against the snapshot loaded from the server:
          //  • new tiers (temp "tier_" id)      → POST
          //  • existing tiers with changed fields → PATCH
          //  • saved tiers no longer present      → DELETE
          const currentIds = new Set(tiers.map((t) => String(t.id)));
          const ops = [];
          tiers.forEach((tier, idx) => {
            if (String(tier.id).startsWith("tier_")) {
              ops.push(API.createTier(slug, tierPayload(tier, idx)));
              return;
            }
            const orig = originalTiers.find((o) => String(o.id) === String(tier.id));
            const changed =
              !orig ||
              orig.name !== tier.name ||
              (orig.description ?? "") !== (tier.description ?? "") ||
              orig.price !== tier.price ||
              orig.perPerson !== tier.perPerson ||
              (orig.minPerPerson ?? "1") !== (tier.minPerPerson ?? "1") ||
              orig.available !== tier.available ||
              (orig.admits ?? "1") !== (tier.admits ?? "1");
            if (changed) ops.push(API.updateTier(slug, tier.id, tierPayload(tier, idx)));
          });
          originalTiers.forEach((orig) => {
            if (!currentIds.has(String(orig.id))) {
              ops.push(API.deleteTier(slug, orig.id));
            }
          });
          tierOps = ops;
        } else {
          tierOps = tiers.map((tier, idx) => API.createTier(slug, tierPayload(tier, idx)));
        }

        if (tierOps.length > 0) {
          const results = await Promise.allSettled(tierOps);
          const failures = results.filter((r) => r.status === "rejected");
          if (failures.length > 0) {
            toast.error("Some ticket types didn't save", {
              description: `Your event is saved, but ${failures.length === 1 ? "1 ticket type" : `${failures.length} ticket types`} didn't. Open ${failures.length === 1 ? "it" : "them"} and save again.`,
            });
          }
        }

        const questionPayload = questions.map(questionToServer);
        if (JSON.stringify(questionPayload) !== originalQuestions) {
          try {
            await API.saveFormQuestions(slug, questionPayload);
          } catch (qErr) {
            toast.error("Questions didn't save", { description: "Your event is saved, but its questions aren't. Open Questions and save again." });
          }
        }

        // A repeating event: copy it (with its ticket types and questions, now saved) onto the other dates.
        let repeatedOn = 0;
        if (!editSlug && repeatRule !== "none") {
          const more = repeatOccurrences.slice(1).filter((d) => !skipped.includes(d));
          if (more.length) {
            try {
              const copies = await API.repeatEvent(slug, more);
              repeatedOn = copies?.events?.length || 0;
            } catch (rErr) {
              toast.error("The other dates weren't created", { description: `Your first event is saved. ${rErr.message || "Try repeating it again from the event page."}` });
            }
          }
        }

        // Count the event as created when it goes live (a new publish, or a draft being published).
        if (!isDraft && (!editSlug || wasDraft)) {
          trackCreateEvent({ eventId: response.id, eventSlug: slug, category, organiserId: response.owner });
        }

        const dates = repeatedOn ? ` on ${repeatedOn + 1} dates` : "";
        toast.success(editSlug ? "Event updated" : isDraft ? `Draft saved${dates}` : `Event published${dates}`);
        if (editSlug) {
          // Publishing a draft is the moment to show the share modal.
          const justPublished = wasDraft && !isDraft;
          router.push(`/dashboard/events/${editSlug}${justPublished ? "?published=1" : ""}`);
        } else if (isDraft) {
          router.push(`/dashboard/events/${response.slug}`);
        } else {
          router.push(`/dashboard/events/${response.slug || response.id}?published=1`);
        }
      }
    } catch (err) {
      console.error(err);
      toast.error("Couldn't save event", { description: err.message });
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className={embedded ? "" : "min-h-screen bg-[#F7F9FC]"}>
      <div className="bg-white border-b border-gray-100 px-4 md:px-6 py-3 flex flex-col md:flex-row md:items-center justify-between gap-3 sticky top-0 z-10">
        <div className="flex items-center gap-2">
          <button onClick={() => router.back()} className="flex items-center justify-center w-7 h-7 rounded-lg text-gray-500 hover:text-gray-800 hover:bg-gray-50 transition-colors shrink-0">
            <HugeiconsIcon icon={ArrowLeft01Icon} size={14} color="#6b7280" />
          </button>
          <span className="text-gray-200 text-sm">/</span>
          <h1 className="text-base md:text-lg font-bold text-gray-900 truncate">
            {editSlug ? "Edit event" : "Create event"}
          </h1>
        </div>
        <div className="fixed bottom-0 inset-x-0 z-20 grid grid-cols-2 gap-2 bg-white border-t border-gray-200 px-4 pt-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] md:static md:z-auto md:flex md:w-auto md:items-center md:gap-2.5 md:bg-transparent md:border-0 md:p-0">
          {canSaveDraft && (
            <button
              onClick={() => handleSubmit(true)}
              disabled={isSubmitting}
              className="border border-gray-200 text-gray-700 text-sm min-h-[44px] md:min-h-0 md:text-xs font-semibold px-3 py-2 rounded-xl hover:bg-gray-50 transition-colors disabled:opacity-40 text-center w-full md:w-auto"
            >
              Save draft
            </button>
          )}
          <button
            onClick={() => handleSubmit(false)}
            disabled={isSubmitting}
            className={`bg-blue-600 text-white text-sm min-h-[44px] md:min-h-0 md:text-xs font-semibold px-3 py-2 rounded-xl hover:bg-blue-700 transition-colors flex items-center justify-center gap-1 md:gap-1.5 disabled:opacity-40 w-full md:w-auto ${canSaveDraft ? "" : "col-span-2 md:col-span-1"}`}
          >
            {isSubmitting ? (
              <svg className="animate-spin" width="12" height="12" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" className="opacity-25" /><path d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" fill="currentColor" className="opacity-75" /></svg>
            ) : (
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><polyline points="20 6 9 17 4 12" /></svg>
            )}
            {isSubmitting ? (editSlug && !wasDraft ? "Saving…" : "Publishing…") : editSlug && !wasDraft ? "Save changes" : "Publish event"}
          </button>
        </div>
      </div>

      <div className="max-w-[1080px] mx-auto px-4 md:px-6 pt-6 pb-28 md:py-8 flex flex-col lg:flex-row gap-7 items-stretch lg:items-start">

        <div className="w-full lg:flex-1 min-w-0 space-y-3">

          <Collapsible
            id="sec-details"
            title="Event details"
            summary={[categories.find((c) => c.id === category)?.label, eventName.trim()].filter(Boolean).join(", ") || "Name, category and description"}
            open={open.details}
            onToggle={() => toggleStep("details")}
            step={1}
            done={Boolean(eventName.trim())}
          >

            <div className="mb-5">
              <label className="block text-sm font-medium text-gray-700 mb-1.5">Event name</label>
              <input
                type="text"
                value={eventName}
                onChange={e => setEventName(e.target.value)}
                placeholder="Give your event a name"
                className="w-full border border-gray-200 rounded-xl px-4 py-3 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent placeholder-gray-400"
              />
            </div>

            <div className="mb-5">
              <label className="block text-sm font-medium text-gray-700 mb-3">Category</label>
              <div className="flex flex-wrap gap-2">
                {categories.map(cat => {
                  const selected = category === cat.id;
                  return (
                    <button
                      key={cat.id}
                      type="button"
                      onClick={() => setCategory(cat.id)}
                      style={{
                        borderColor: selected ? cat.accent : undefined,
                        backgroundColor: selected ? cat.tint : undefined,
                      }}
                      className={`flex-none flex items-center gap-2 pl-1.5 pr-3.5 py-1.5 rounded-full border transition-colors ${
                        selected
                          ? "font-semibold text-gray-900"
                          : "border-gray-200 text-gray-600 hover:border-gray-300"
                      }`}
                    >
                      <span
                        className="flex items-center justify-center w-[26px] h-[26px] rounded-full flex-none"
                        style={{ backgroundColor: cat.accent }}
                      >
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                          {cat.icon}
                        </svg>
                      </span>
                      <span className="text-sm whitespace-nowrap">{cat.label}</span>
                      {selected && (
                        <span
                          className="flex items-center justify-center w-3.5 h-3.5 rounded-full flex-none"
                          style={{ backgroundColor: cat.accent }}
                        >
                          <svg width="8" height="8" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
                            <polyline points="20 6 9 17 4 12" />
                          </svg>
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1.5">Description</label>
              <RichTextEditor
                value={description}
                onChange={setDescription}
              />
            </div>
          </Collapsible>

          <Collapsible
            id="sec-date"
            title="Date & location"
            summary={[formatDisplayDate(date)?.main, formatDisplayTime(timeFrom), where === "online" ? "Online" : where === "both" ? (venue.trim() ? `${venue.trim()} and online` : "Online") : venue.trim()].filter(Boolean).join(", ") || "When and where it happens"}
            open={open.date}
            onToggle={() => toggleStep("date")}
            step={2}
            done={Boolean(date && timeFrom && (where === "inperson" ? venue.trim() : virtualLink.trim()))}
          >
            <div className="space-y-4">
              <div>
                <span id="when-l" className="block text-sm font-medium text-gray-700 mb-1.5">When</span>
                <div role="group" aria-labelledby="when-l" className="flex max-w-[560px] flex-wrap items-stretch gap-0.5 rounded-[14px] bg-[#EAEEF5] p-0.5 focus-within:[&_label]:shadow-none">
                  <label className="flex min-w-0 flex-[1_1_100%] rounded-t-xl rounded-b-[4px] bg-white focus-within:shadow-[inset_0_0_0_2px_#3669F6] sm:flex-[1.5_1_0] sm:rounded-l-xl sm:rounded-r-[4px] sm:rounded-b-xl">
                    <span className="sr-only">Date</span>
                    <input
                      type="date"
                      value={date}
                      onChange={e => setDate(e.target.value)}
                      className={`h-12 w-full min-w-0 rounded-[inherit] border-0 bg-transparent px-3 text-[15px] font-bold tabular-nums outline-none ${date ? "text-gray-900" : "text-gray-400"}`}
                    />
                  </label>
                  <label className="flex min-w-0 flex-1 rounded-bl-xl rounded-[4px] bg-white focus-within:shadow-[inset_0_0_0_2px_#3669F6] sm:rounded-[4px]">
                    <span className="sr-only">Starts</span>
                    <input
                      type="time"
                      value={timeFrom}
                      onChange={e => setTimeFrom(e.target.value)}
                      className={`h-12 w-full min-w-0 rounded-[inherit] border-0 bg-transparent px-3 text-[15px] font-bold tabular-nums outline-none max-sm:[&::-webkit-calendar-picker-indicator]:hidden ${timeFrom ? "text-gray-900" : "text-gray-400"}`}
                    />
                  </label>
                  <span aria-hidden="true" className="flex items-center rounded-[4px] bg-white px-0.5 font-bold text-[#8A91A0]">–</span>
                  <label className="flex min-w-0 flex-1 rounded-br-xl rounded-[4px] bg-white focus-within:shadow-[inset_0_0_0_2px_#3669F6] sm:rounded-r-xl">
                    <span className="sr-only">Ends (optional)</span>
                    <input
                      type="time"
                      value={timeTo}
                      onChange={e => setTimeTo(e.target.value)}
                      className={`h-12 w-full min-w-0 rounded-[inherit] border-0 bg-transparent px-3 text-[15px] font-bold tabular-nums outline-none max-sm:[&::-webkit-calendar-picker-indicator]:hidden ${timeTo ? "text-gray-900" : "text-gray-400"}`}
                    />
                  </label>
                </div>

                {!editSlug && date && (
                  <div className="relative mt-3 self-start">
                    <button
                      type="button"
                      aria-haspopup="dialog"
                      aria-expanded={repeatOpen}
                      aria-controls="repeat-panel"
                      onClick={() => setRepeatOpen((v) => !v)}
                      className={`inline-flex min-h-[44px] max-w-full items-center gap-2 rounded-full px-3 text-sm font-bold transition-[background-color,transform] active:scale-[0.97] md:min-h-[36px] ${repeatRule === "none" ? "bg-[#F1F3F7] text-gray-700" : "bg-[#EEF3FF] text-[#2451D6]"}`}
                    >
                      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M17 2l4 4-4 4M3 11V9a3 3 0 0 1 3-3h15M7 22l-4-4 4-4M21 13v2a3 3 0 0 1-3 3H3" /></svg>
                      <span className="truncate">
                        {repeatRule === "none"
                          ? "Does not repeat"
                          : `${repeatOptions(date).find(([v]) => v === repeatRule)?.[1]} · ${repeatOccurrences.length - skipped.length} dates`}
                      </span>
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className={`shrink-0 transition-transform ${repeatOpen ? "rotate-180" : ""}`}><path d="M6 9l6 6 6-6" /></svg>
                    </button>

                    {repeatOpen && (
                      <div className="fixed inset-0 z-40 flex items-end sm:absolute sm:inset-auto sm:left-0 sm:top-[calc(100%+6px)] sm:z-[14] sm:block">
                      <button type="button" aria-label="Close" tabIndex={-1} onClick={() => setRepeatOpen(false)} className="absolute inset-0 border-0 bg-[rgba(20,22,28,.32)] sm:hidden" />
                      <div
                        id="repeat-panel"
                        role="dialog"
                        aria-label="Repeat"
                        onKeyDown={(e) => e.key === "Escape" && setRepeatOpen(false)}
                        className="relative box-border max-h-[85vh] w-full overflow-y-auto rounded-t-3xl bg-white p-2 pb-[calc(16px+env(safe-area-inset-bottom))] shadow-[0_1px_2px_rgba(20,22,28,.06),0_16px_36px_-12px_rgba(20,22,28,.28)] sm:max-h-none sm:w-[380px] sm:max-w-[calc(100vw-32px)] sm:overflow-visible sm:rounded-[18px] sm:p-1.5 sm:pb-1.5"
                      >
                        <span aria-hidden="true" className="mx-auto mb-2 mt-0.5 block h-1 w-10 rounded-full bg-[#CBD3DF] sm:hidden" />
                        <div role="radiogroup" aria-label="Repeat" className="flex flex-col">
                          {repeatOptions(date).map(([v, label]) => (
                            <button
                              key={v}
                              type="button"
                              role="radio"
                              aria-checked={repeatRule === v}
                              onClick={() => { setRepeatRule(v); setSkipped([]); }}
                              className="flex min-h-[44px] items-center justify-between gap-3 rounded-[10px] px-3 text-left text-[15px] text-gray-900 hover:bg-[#F7F9FC] aria-checked:font-extrabold"
                            >
                              <span>{label}</span>
                              {repeatRule === v && (
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#3669F6" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M20 6L9 17l-5-5" /></svg>
                              )}
                            </button>
                          ))}
                        </div>

                        {repeatRule !== "none" && (
                          <>
                            <div className="flex items-center justify-between gap-3 px-3 pb-1 pt-3">
                              <span id="repeat-count-l" className="text-sm font-extrabold text-gray-900">How many dates</span>
                              <div role="radiogroup" aria-labelledby="repeat-count-l" className="inline-flex rounded-full bg-[#EAEEF5] p-[3px]">
                                {REPEAT_COUNTS.map((n) => (
                                  <button
                                    key={n}
                                    type="button"
                                    role="radio"
                                    aria-checked={repeatCount === n}
                                    onClick={() => { setRepeatCount(n); setSkipped([]); }}
                                    className={`min-h-[36px] min-w-[40px] rounded-full px-2.5 text-sm font-bold transition-colors ${repeatCount === n ? "bg-white text-gray-900 shadow-[0_1px_2px_rgba(20,22,28,.08)]" : "text-gray-600 hover:text-gray-900"}`}
                                  >
                                    {n}
                                  </button>
                                ))}
                              </div>
                            </div>
                            <ul className="m-0 mx-1.5 mt-2 flex max-h-[220px] list-none flex-col gap-0.5 overflow-y-auto rounded-[14px] bg-[#F7F9FC] p-1.5">
                              {repeatOccurrences.map((iso, i) => {
                                const off = skipped.includes(iso);
                                return (
                                  <li key={iso} className={`flex min-h-[48px] items-center gap-3 rounded-xl bg-white pl-3 pr-1 transition-opacity ${off ? "opacity-55" : ""}`}>
                                    <span className={`min-w-0 flex-1 text-[15px] font-bold tabular-nums ${off ? "line-through" : ""}`}>{repeatLabel(iso)}</span>
                                    {i === 0 ? (
                                      <span className="px-3 text-xs font-bold text-gray-500">First date</span>
                                    ) : (
                                      <button
                                        type="button"
                                        aria-label={`${off ? "Bring back" : "Skip"} ${repeatLabel(iso)}`}
                                        onClick={() => setSkipped((list) => (off ? list.filter((x) => x !== iso) : [...list, iso]))}
                                        className={`min-h-[44px] rounded-lg px-3 text-sm font-extrabold ${off ? "text-[#2451D6]" : "text-gray-600"}`}
                                      >
                                        {off ? "Undo" : "Skip"}
                                      </button>
                                    )}
                                  </li>
                                );
                              })}
                            </ul>
                            <p className="m-0 px-3 pt-2 text-xs text-gray-500">Each date gets its own tickets and check-in. Skip any you can&rsquo;t make.</p>
                          </>
                        )}
                        <div className="flex justify-end px-1 pt-3">
                          <button type="button" onClick={() => setRepeatOpen(false)} className="min-h-[44px] rounded-full bg-[#3669F6] px-[18px] text-sm font-bold text-white transition-colors hover:bg-[#2F5EE0]">Done</button>
                        </div>
                      </div>
                      </div>
                    )}
                  </div>
                )}
              </div>

              <div>
                <span id="where-l" className="block text-sm font-medium text-gray-700 mb-1.5">Where</span>
                <div role="radiogroup" aria-labelledby="where-l" className="flex gap-0.5 rounded-xl bg-[#EAEEF5] p-1">
                  {[["inperson", "In person"], ["online", "Online"], ["both", "Both"]].map(([v, label]) => (
                    <button
                      key={v}
                      type="button"
                      role="radio"
                      aria-checked={where === v}
                      onClick={() => setWhere(v)}
                      className={`min-h-[44px] flex-1 rounded-[9px] text-[13px] font-bold transition-colors ${where === v ? "bg-white text-gray-900 shadow-[0_1px_2px_rgba(20,22,28,.08)]" : "text-[#5B6272] hover:text-gray-900"}`}
                    >
                      {label}
                    </button>
                  ))}
                </div>
              </div>

              {inPerson && (
              <div className="relative">
                <label htmlFor="venue" className="sr-only">Venue</label>
                <div className="relative">
                  <HugeiconsIcon icon={Location01Icon} size={15} color="#9ca3af" className="absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                  <input
                    id="venue"
                    type="text"
                    value={venue}
                    onChange={e => handleVenueChange(e.target.value)}
                    onBlur={() => setTimeout(() => setShowSuggestions(false), 200)}
                    onFocus={() => venueSuggestions.length > 0 && setShowSuggestions(true)}
                    placeholder="Eko Convention Centre, Victoria Island"
                    className="w-full border border-gray-200 rounded-xl pl-9 pr-4 py-3 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent placeholder-gray-400"
                    autoComplete="off"
                  />
                </div>

                {showSuggestions && venueSuggestions.length > 0 && (
                  <div className="absolute z-50 left-0 right-0 mt-1 bg-white border border-gray-200 rounded-xl shadow-lg overflow-hidden">
                    {venueSuggestions.map((s, i) => (
                      <button
                        key={i}
                        type="button"
                        onMouseDown={() => {
                          const label = s.display_name.split(",").slice(0, 3).join(", ").trim();
                          setVenue(label);
                          setVenueCoords({ lat: parseFloat(s.lat), lon: parseFloat(s.lon) });
                          setShowSuggestions(false);
                          setVenueSuggestions([]);
                        }}
                        className="w-full text-left px-4 py-3 text-sm text-gray-700 hover:bg-blue-50 border-b border-gray-50 last:border-0 flex items-start gap-2.5"
                      >
                        <HugeiconsIcon icon={Location01Icon} size={13} color="#9ca3af" className="shrink-0 mt-0.5" />
                        <span className="leading-snug line-clamp-2">{s.display_name}</span>
                      </button>
                    ))}
                  </div>
                )}

                {venueCoords && (
                  <div className="mt-3 rounded-xl overflow-hidden border border-gray-200" style={{ height: "200px" }}>
                    <iframe
                      title="venue-map-preview"
                      width="100%"
                      height="100%"
                      style={{ border: "none" }}
                      loading="lazy"
                      src={`https://www.openstreetmap.org/export/embed.html?bbox=${venueCoords.lon - 0.01},${venueCoords.lat - 0.01},${venueCoords.lon + 0.01},${venueCoords.lat + 0.01}&layer=mapnik&marker=${venueCoords.lat},${venueCoords.lon}`}
                    />
                  </div>
                )}
              </div>
              )}

              {online && (
                <div>
                  <label htmlFor="virtual-link" className="sr-only">Joining link</label>
                  <div className="relative">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#8A91A0" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2">
                      <path d="M10 14a4 4 0 0 0 6 0l3-3a4 4 0 0 0-6-6l-1 1M14 10a4 4 0 0 0-6 0l-3 3a4 4 0 0 0 6 6l1-1" />
                    </svg>
                    <input
                      id="virtual-link"
                      type="url"
                      inputMode="url"
                      value={virtualLink}
                      onChange={e => setVirtualLink(e.target.value)}
                      placeholder="Paste the joining link"
                      className="w-full border border-gray-200 rounded-xl pl-9 pr-4 py-3 min-h-[46px] text-base md:text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    />
                  </div>
                  <p className="mt-1.5 text-xs text-gray-500">Guests get it on their ticket and by email. For paid events, only ticket holders see it.</p>
                </div>
              )}

              <label className="mt-3 flex cursor-pointer items-start gap-3 rounded-xl border border-gray-200 px-4 py-3">
                <input
                  type="checkbox"
                  checked={addressPrivate}
                  onChange={(e) => setAddressPrivate(e.target.checked)}
                  className="mt-0.5 h-4 w-4 shrink-0 accent-blue-600"
                />
                <span className="text-sm">
                  <span className="block font-semibold text-gray-900">
                    Share the {where === "online" ? "link" : where === "both" ? "address and link" : "address"} after guests get a ticket
                  </span>
                  <span className="block text-gray-500">
                    Only ticket holders see {where === "online" ? "the link" : where === "both" ? "them" : "the venue"}, on their ticket and in their email.
                  </span>
                </span>
              </label>
            </div>
          </Collapsible>

          <Collapsible
            id="sec-tiers"
            title="Ticket types"
            summary={
              [
                capacity.trim() ? `${capacity} seats` : "Unlimited seats",
                tiers.length > 0 ? `${tiers.length} ticket type${tiers.length === 1 ? "" : "s"}` : null,
                tiers.length === 0 ? `up to ${maxPerPerson} per person` : null,
              ].filter(Boolean).join(", ")
            }
            open={open.tiers}
            onToggle={() => toggleStep("tiers")}
            step={3}
            done={tiers.length > 0}
            action={
              <button
                type="button"
                onClick={() => { setOpen((o) => ({ ...o, details: false, date: false, questions: false, tiers: true })); addTier(); }}
                className="flex items-center gap-1.5 min-h-[44px] md:min-h-0 px-2 text-blue-600 text-sm font-semibold hover:text-blue-700 transition-colors"
              >
                <HugeiconsIcon icon={Add01Icon} size={15} color="#2563eb" />
                Add ticket type
              </button>
            }
          >
            <div className="grid gap-4 md:grid-cols-2 mb-5">
              <div>
                <label htmlFor="total-capacity" className="block text-sm font-medium text-gray-700 mb-1.5">Total capacity</label>
                <input
                  id="total-capacity"
                  type="text"
                  inputMode="numeric"
                  value={capacity}
                  onChange={(e) => setCapacity(e.target.value.replace(/[^\d]/g, ""))}
                  placeholder="Unlimited"
                  className="w-full border border-gray-200 rounded-xl px-4 py-3 min-h-[46px] text-base md:text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
                <p className="mt-1.5 text-xs text-gray-500">Leave empty for no limit.</p>
              </div>
              {tiers.length === 0 && <div>
                <label htmlFor="max-per-person" className="block text-sm font-medium text-gray-700 mb-1.5">Tickets per person</label>
                <select
                  id="max-per-person"
                  value={maxPerPerson}
                  onChange={(e) => setMaxPerPerson(e.target.value)}
                  className="w-full border border-gray-200 rounded-xl bg-white px-4 py-3 min-h-[46px] text-base md:text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                >
                  {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => (
                    <option key={n} value={String(n)}>{n}</option>
                  ))}
                </select>
                <p className="mt-1.5 text-xs text-gray-500">Most tickets one buyer can get per order.</p>
              </div>}
            </div>
            {tierAllocationWarning && (
              <p className="mb-4 rounded-lg bg-amber-50 border border-amber-100 px-3 py-2 text-sm text-amber-800">{tierAllocationWarning}</p>
            )}

            <div className="space-y-2">
              {tiers.map((tier, idx) => (
                <div key={tier.id}>
                  {editingTierId === tier.id ? (
                    /* Editing state */
                    <div className="border border-blue-200 bg-blue-50/40 rounded-xl p-4 space-y-3">
                      <div className="grid grid-cols-3 gap-3">
                        <div className="col-span-2">
                          <label className="text-xs font-medium text-gray-600 mb-1 block">Ticket type name</label>
                          <input
                            type="text"
                            value={editTierData.name}
                            onChange={e => setEditTierData(p => ({ ...p, name: e.target.value }))}
                            className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                          />
                        </div>
                        <div>
                          <label className="text-xs font-medium text-gray-600 mb-1 block">Tickets available</label>
                          <input
                            type="text"
                            value={editTierData.available}
                            onChange={e => setEditTierData(p => ({ ...p, available: e.target.value }))}
                            className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                            placeholder="Unlimited"
                          />
                          {parseInt(editTierData.admits, 10) > 1 && parseInt(editTierData.available, 10) > 0 && (
                            <p className="text-xs text-gray-500 mt-1">
                              Counted in people: {parseInt(editTierData.available, 10)} people is {Math.floor(parseInt(editTierData.available, 10) / parseInt(editTierData.admits, 10))} groups of {parseInt(editTierData.admits, 10)}.
                            </p>
                          )}
                        </div>
                      </div>
                      <div>
                        <label htmlFor={`tier-desc-${tier.id}`} className="text-xs font-medium text-gray-600 mb-1 block">Description <span className="text-gray-400 font-normal">(optional)</span></label>
                        <textarea
                          id={`tier-desc-${tier.id}`}
                          rows={2}
                          maxLength={200}
                          value={editTierData.description ?? ""}
                          onChange={e => setEditTierData(p => ({ ...p, description: e.target.value }))}
                          className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
                          placeholder="e.g. Admits two people, includes one drink each"
                        />
                        <p className="mt-1 text-xs text-gray-500 text-right">{(editTierData.description ?? "").length}/200</p>
                      </div>
                      <div>
                        <div className="grid grid-cols-2 gap-3">
                          <div>
                            <label htmlFor={`min-per-person-${tier.id}`} className="text-xs font-medium text-gray-600 mb-1 block">Minimum per order</label>
                            <select
                              id={`min-per-person-${tier.id}`}
                              value={editTierData.minPerPerson ?? "1"}
                              disabled={parseInt(editTierData.admits, 10) > 1}
                              onChange={e => setEditTierData(p => {
                                const min = parseInt(e.target.value, 10);
                                const max = parseInt(p.perPerson, 10);
                                // Raising the minimum past the maximum lifts the maximum with it.
                                return { ...p, minPerPerson: e.target.value, perPerson: !isNaN(max) && max < min ? e.target.value : p.perPerson };
                              })}
                              className="w-full border border-gray-200 rounded-lg bg-white px-3 py-2 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-50 disabled:text-gray-400"
                            >
                              {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => (
                                <option key={n} value={String(n)}>{n}</option>
                              ))}
                            </select>
                          </div>
                          <div>
                            <label htmlFor={`per-person-${tier.id}`} className="text-xs font-medium text-gray-600 mb-1 block">Maximum per order</label>
                            <select
                              id={`per-person-${tier.id}`}
                              value={editTierData.perPerson ?? "5"}
                              disabled={parseInt(editTierData.admits, 10) > 1}
                              onChange={e => setEditTierData(p => {
                                const max = parseInt(e.target.value, 10);
                                const min = parseInt(p.minPerPerson, 10);
                                // Lowering the maximum below the minimum pulls the minimum down.
                                return { ...p, perPerson: e.target.value, minPerPerson: !isNaN(max) && min > max ? e.target.value : p.minPerPerson };
                              })}
                              className="w-full border border-gray-200 rounded-lg bg-white px-3 py-2 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-50 disabled:text-gray-400"
                            >
                              <option value="Unlimited">No limit</option>
                              {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => (
                                <option key={n} value={String(n)}>{n}</option>
                              ))}
                            </select>
                          </div>
                        </div>
                        <p className="mt-1 text-xs text-gray-500">
                          {parseInt(editTierData.admits, 10) > 1
                            ? `Admits ${parseInt(editTierData.admits, 10)} people. Bought one at a time.`
                            : (() => {
                                const min = parseInt(editTierData.minPerPerson, 10) || 1;
                                const max = parseInt(editTierData.perPerson, 10);
                                if (!isNaN(max) && min === max && min > 1) return `Sold in sets of ${min}.`;
                                if (min > 1) return `Buyers take at least ${min}.`;
                                return "Fewest and most per order.";
                              })()}
                        </p>
                      </div>
                      <div>
                        <label className="text-xs font-medium text-gray-600 mb-1 block">Price (₦)</label>
                        <input
                          type="text"
                          inputMode="decimal"
                          value={editTierData.price}
                          onChange={e => {
                            // A number input silently reports "" the moment a comma
                            // sneaks in (e.g. "5,000"), which downstream treated as
                            // "no price" and made the tier free. Strip anything but
                            // digits and a single decimal point instead.
                            const cleaned = e.target.value.replace(/[^0-9.]/g, "");
                            setEditTierData(p => ({ ...p, price: cleaned }));
                          }}
                          className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                          placeholder="e.g. 8500"
                        />
                      </div>
                      <div className="flex gap-2">
                        <button type="button" onClick={saveEditTier} className="bg-blue-600 text-white text-xs font-semibold px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors">Save ticket type</button>
                        <button type="button" onClick={() => setEditingTierId(null)} className="border border-gray-200 text-gray-600 text-xs font-medium px-4 py-2 rounded-lg hover:bg-gray-50 transition-colors">Cancel</button>
                      </div>
                    </div>
                  ) : confirmDeleteTierId === tier.id ? (
                    /* Delete confirmation */
                    <div role="alertdialog" aria-label={`Delete ${tier.name}?`} className="flex flex-wrap items-center gap-3 p-4 border border-red-200 bg-red-50 rounded-xl">
                      <p className="flex-1 min-w-0 text-sm text-red-700">
                        <span className="font-semibold">Delete {tier.name}?</span> People choosing tickets won&apos;t see it any more.
                      </p>
                      <button type="button" onClick={() => { deleteTier(tier.id); setConfirmDeleteTierId(null); }} className="bg-red-600 text-white text-xs font-semibold px-4 py-2 rounded-lg hover:bg-red-700 transition-colors">Delete ticket type</button>
                      <button type="button" onClick={() => setConfirmDeleteTierId(null)} className="border border-gray-200 bg-white text-gray-600 text-xs font-medium px-4 py-2 rounded-lg hover:bg-gray-50 transition-colors">Keep it</button>
                    </div>
                  ) : (
                    /* Display state */
                    <div className="flex items-center gap-3 p-4 border border-gray-100 rounded-xl hover:border-gray-200 transition-colors">
                      <span className="text-gray-300 cursor-grab">
                        <HugeiconsIcon icon={DragDropVerticalIcon} size={16} color="#d1d5db" />
                      </span>
                      <div className="flex-1 min-w-0">
                        <p className="font-semibold text-gray-900 text-sm">{tier.name}</p>
                        {tier.description && <p className="text-xs text-gray-600 mt-0.5 break-words">{tier.description}</p>}
                        <p className="text-xs text-gray-400 mt-0.5">
                          {!tier.available || tier.available === "Unlimited" ? "Unlimited" : `${tier.available} available`}
                          {`, ${describeTicketLimits({
                            admits_count: parseInt(tier.admits, 10),
                            min_tickets_per_person: parseInt(tier.minPerPerson, 10) || 1,
                            max_tickets_per_person: tier.perPerson && tier.perPerson !== "Unlimited" ? parseInt(tier.perPerson, 10) : null,
                          }).toLowerCase()}`}
                        </p>
                      </div>
                      <div className="mr-2 text-right">
                        <p className="font-bold text-gray-900 text-sm">
                          {tier.price ? fmt(parseFloat(tier.price)) : "Free"}
                        </p>
                        {parseInt(tier.admits, 10) > 1 ? (
                          <p className="text-xs text-gray-500">for {tier.admits} people</p>
                        ) : parseInt(tier.minPerPerson, 10) > 1 ? (
                          <p className="text-xs text-gray-500">per ticket</p>
                        ) : null}
                      </div>
                      <button type="button" onClick={() => startEditTier(tier)} aria-label={`Edit ${tier.name}`} className="text-gray-400 hover:text-gray-700 transition-colors p-1">
                        <HugeiconsIcon icon={Edit01Icon} size={15} color="currentColor" />
                      </button>
                      {tiers.length > 1 && (
                        <button type="button" onClick={() => setConfirmDeleteTierId(tier.id)} aria-label={`Delete ${tier.name}`} className="text-red-400 hover:text-red-600 transition-colors p-1">
                          <HugeiconsIcon icon={Delete01Icon} size={15} color="currentColor" />
                        </button>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>

            <p className="text-xs text-gray-400 mt-4">
              Add one ticket type per price. Leave the price blank for a free ticket.
            </p>
          </Collapsible>

          <Collapsible
            id="sec-questions"
            title="Questions for attendees"
            summary={[collectPhone && "Phone number", questions.length && `${questions.length} question${questions.length === 1 ? "" : "s"}`].filter(Boolean).join(", ") || "None yet. Skip if you don't need any"}
            open={open.questions}
            onToggle={() => toggleStep("questions")}
            step={4}
            done={questions.length > 0 || collectPhone}
          >
            <p className="text-sm text-[#5B6272] mb-4">Name and email are always collected.</p>
            <div className="space-y-3">
              {collectPhone && (
                <div className="flex items-center justify-between gap-3 rounded-2xl border border-[#E3E8F0] p-4">
                  <span className="flex flex-col">
                    <span className="text-sm font-bold text-[#14161C]">Phone number</span>
                    <span className="text-xs text-[#5B6272]">Buyers can leave it empty.</span>
                  </span>
                  <button type="button" onClick={() => setCollectPhone(false)} aria-label="Remove phone number" className="min-h-[46px] px-3 text-sm font-semibold text-[#5B6272] hover:text-[#14161C]">
                    Remove
                  </button>
                </div>
              )}
              {questions.map((q, qi) => (
                <div key={q.key} className="rounded-2xl border border-[#E3E8F0] p-4 space-y-3">
                  <div className="flex items-start gap-2">
                    <label className="flex-1 min-w-0">
                      <span className="sr-only">Question {qi + 1}</span>
                      <input
                        type="text"
                        value={q.question}
                        onChange={(e) => updateQuestion(q.key, { question: e.target.value })}
                        placeholder="Type your question"
                        maxLength={255}
                        className="w-full border border-gray-200 rounded-xl px-4 py-3 min-h-[46px] text-base md:text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                    </label>
                    <button type="button" onClick={() => removeQuestion(q.key)} aria-label={`Remove question ${qi + 1}`} className="min-h-[46px] px-3 text-sm font-semibold text-[#5B6272] hover:text-[#14161C]">
                      Remove
                    </button>
                  </div>

                  <div className="p-1 rounded-xl bg-[#F3F6FB] flex gap-0.5" role="group" aria-label="Answer type">
                    {QUESTION_KINDS.map((k) => (
                      <button
                        key={k.id}
                        type="button"
                        aria-pressed={q.kind === k.id}
                        onClick={() => updateQuestion(q.key, { kind: k.id })}
                        className={`flex-1 min-h-[38px] rounded-[9px] text-[13px] md:text-sm font-bold text-[#14161C] ${q.kind === k.id ? "bg-white shadow-[0_2px_8px_rgba(20,22,28,0.10)]" : ""}`}
                      >
                        {k.label}
                      </button>
                    ))}
                  </div>

                  {q.kind === "choice" && (
                    <div className="space-y-2">
                      {q.options.map((opt, oi) => (
                        <div key={oi} className="flex items-center gap-2">
                          <input
                            type="text"
                            value={opt}
                            onChange={(e) => updateQuestion(q.key, { options: q.options.map((o, i) => (i === oi ? e.target.value : o)) })}
                            placeholder={`Choice ${oi + 1}`}
                            maxLength={100}
                            aria-label={`Choice ${oi + 1} for question ${qi + 1}`}
                            className="flex-1 min-w-0 border border-gray-200 rounded-xl px-4 py-2.5 min-h-[44px] text-base md:text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                          />
                          {q.options.length > 2 && (
                            <button
                              type="button"
                              onClick={() => updateQuestion(q.key, { options: q.options.filter((_, i) => i !== oi) })}
                              aria-label={`Remove choice ${oi + 1}`}
                              className="min-h-[44px] px-2 text-sm text-[#5B6272] hover:text-[#14161C]"
                            >
                              ✕
                            </button>
                          )}
                        </div>
                      ))}
                      {q.options.length < 20 && (
                        <button type="button" onClick={() => updateQuestion(q.key, { options: [...q.options, ""] })} className="text-sm font-extrabold text-[#2451D6] min-h-[40px]">
                          + Add choice
                        </button>
                      )}
                      <label className="flex items-center gap-2 text-sm text-[#3B4252]">
                        <input type="checkbox" checked={q.several} onChange={(e) => updateQuestion(q.key, { several: e.target.checked })} className="w-4 h-4" />
                        Allow more than one answer
                      </label>
                    </div>
                  )}
                  {q.kind === "yesno" && <p className="text-sm text-[#5B6272]">Attendees choose Yes or No.</p>}
                  {q.kind === "textarea" && <p className="text-sm text-[#5B6272]">Attendees type their own answer.</p>}

                  <label className="flex items-center gap-2 text-sm font-bold text-[#14161C]">
                    <input type="checkbox" checked={q.required} onChange={(e) => updateQuestion(q.key, { required: e.target.checked })} className="w-4 h-4" />
                    Required
                  </label>
                </div>
              ))}
            </div>

            <div className="flex flex-wrap gap-2 mt-4">
              {questions.length < 20 && (
                <button type="button" onClick={() => setQuestions((l) => [...l, newQuestion()])} className="h-9 px-4 rounded-full bg-[#3669F6] text-white text-[13px] font-bold">
                  + Add question
                </button>
              )}
              {!collectPhone && (
                <button type="button" onClick={() => setCollectPhone(true)} className="h-9 px-3 rounded-full border border-dashed border-[#C9D0DC] bg-white text-[13px] font-bold text-[#14161C]">
                  + Phone number
                </button>
              )}
              {QUESTION_SUGGESTIONS.filter((sg) => !questions.some((q) => q.question === sg.question)).map((sg) => (
                <button
                  key={sg.question}
                  type="button"
                  onClick={() => setQuestions((l) => [...l, newQuestion({ question: sg.question, kind: sg.kind, options: sg.options.length ? sg.options : ["", ""] })])}
                  className="min-h-9 px-3 py-1.5 text-left rounded-[18px] border border-dashed border-[#C9D0DC] bg-white text-[13px] font-bold text-[#14161C]"
                >
                  + {sg.question}
                </button>
              ))}
            </div>
          </Collapsible>
        </div>

        <div className="lg:w-[340px] shrink-0 w-full space-y-3 lg:sticky lg:top-24">

          <div className="bg-white rounded-[20px] border border-[#E3E8F0] p-[18px]">
            <div className="flex items-baseline justify-between">
              <span className="text-[15px] font-extrabold text-[#14161C]">Ready to publish</span>
              <span className="text-[13px] font-extrabold text-[#2451D6]">{doneCount} of {checklist.length}</span>
            </div>
            <div className="mt-2.5 h-1.5 rounded-full bg-[#EDF0F5] overflow-hidden" role="progressbar" aria-valuemin={0} aria-valuemax={checklist.length} aria-valuenow={doneCount} aria-label="Ready to publish">
              <div className="h-1.5 bg-[#2F9E6E] transition-[width] motion-reduce:transition-none" style={{ width: `${(doneCount / checklist.length) * 100}%` }} />
            </div>
            <p className="mt-2.5 text-[13px] text-[#5B6272]">
              {nextTodo ? `Next: ${nextTodo.label.charAt(0).toLowerCase()}${nextTodo.label.slice(1)}.` : "Everything is in. Publish when you're ready."}
            </p>
          </div>

          <Collapsible
            id="sec-cover"
            size="sm"
            title="Cover image"
            summary={imagePreview ? "Image added" : "No image yet"}
            open={open.cover}
            onToggle={() => toggle("cover")}
          >
            <input type="file" ref={fileInputRef} onChange={handleImageChange} className="hidden" accept="image/*" />
            <div
              onClick={() => fileInputRef.current?.click()}
              className="rounded-xl overflow-hidden cursor-pointer relative"
              style={{ aspectRatio: "16 / 9", maxWidth: "520px" }}
            >
              {imagePreview ? (
                <img src={imagePreview} alt="Cover" className="w-full h-full object-cover" />
              ) : (
                <div className="w-full h-full bg-gray-100 flex flex-col items-center justify-center gap-2">
                  {isImageLoading ? (
                    <svg className="animate-spin" width="20" height="20" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="10" stroke="#6b7280" strokeWidth="4" className="opacity-25" /><path d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" fill="#6b7280" className="opacity-75" /></svg>
                  ) : (
                    <>
                      <HugeiconsIcon icon={Camera01Icon} size={24} color="#6b7280" />
                      <span className="text-sm text-gray-500">Add cover image</span>
                      <span className="text-xs text-gray-400">5MB max</span>
                    </>
                  )}
                </div>
              )}
              {imagePreview && (
                <div className="absolute inset-0 bg-black/30 flex items-center justify-center opacity-0 hover:opacity-100 transition-opacity">
                  <span className="bg-white text-gray-900 text-xs font-semibold px-3 py-1.5 rounded-full flex items-center gap-1.5">
                    <HugeiconsIcon icon={Camera01Icon} size={12} color="#111827" />
                    Replace cover
                  </span>
                </div>
              )}
            </div>
            {cropSrc && (
              <CoverCropModal
                src={cropSrc}
                fileName={cropName}
                onCancel={() => setCropSrc(null)}
                onDone={(file, url) => { setEventImage(file); setImagePreview(url); setCropSrc(null); }}
              />
            )}
          </Collapsible>

          <Collapsible
            id="sec-settings"
            size="sm"
            title="Settings"
            summary={`${eventVisibility ? "Public" : "Private"}, ${passFeeToAttendee ? "fee passed to attendees" : "you cover the fee"}`}
            open={open.settings}
            onToggle={() => toggle("settings")}
          >
            <div className="space-y-4">
              {[
                { label: "Public event", hint: eventVisibility ? undefined : "Only people with the link", value: eventVisibility, toggle: () => setEventVisibility(v => !v) },
                { label: "Show ticket availability", value: showRemainingCount, toggle: () => setShowRemainingCount(v => !v) },
                // { label: "Transferable tickets", value: ticketsTransferable, toggle: () => setTicketsTransferable(v => !v) }, // disabled for now
                { label: `Buyers pay the ${feeInfo.myPercent ?? feeInfo.defaultPercent}% fee`, info: "/pricing", value: passFeeToAttendee, toggle: () => setPassFeeToAttendee(v => !v) },
              ].map(({ label, hint, info, value, toggle }) => (
                <div key={label} className="flex items-center justify-between gap-3">
                  <span className="flex flex-col">
                    <span className="flex items-center gap-1.5 text-sm font-bold text-[#14161C]">
                      {label}
                      {info && (
                        <a
                          href={info}
                          target="_blank"
                          rel="noopener noreferrer"
                          aria-label="How Byro pricing works"
                          title="How Byro pricing works"
                          className="inline-flex shrink-0 text-gray-400 transition-colors hover:text-blue-600 focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-600 rounded-full"
                        >
                          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                            <circle cx="12" cy="12" r="10" />
                            <path d="M12 16v-4M12 8h.01" />
                          </svg>
                        </a>
                      )}
                    </span>
                    {hint && <span className="text-xs text-[#5B6272]">{hint}</span>}
                  </span>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={value}
                    aria-label={label}
                    onClick={toggle}
                    className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${value ? "bg-blue-600" : "bg-gray-200"}`}
                  >
                    <span className={`inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform ${value ? "translate-x-6" : "translate-x-1"}`} />
                  </button>
                </div>
              ))}
            </div>
            <p className="text-xs text-gray-400 mt-3">
              {passFeeToAttendee
                ? "Byro's platform fee is added at checkout."
                : "Byro's platform fee will be deducted from your payout."}
            </p>
          </Collapsible>

          {editSlug && (
            <button
              type="button"
              onClick={() => router.push(`/dashboard/events/${editSlug}`)}
              className="w-full border border-gray-200 text-gray-600 font-medium py-2.5 rounded-xl hover:bg-gray-50 transition-colors text-sm"
            >
              Cancel
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

/* ── Collapsible card: phones only. From tablet up the card is a plain, always-open section. ── */
function Collapsible({ id, title, summary, open, onToggle, action = null, size = "md", step = null, done = false, children }) {
  /* Numbered step: an accordion card on every screen size */
  if (step !== null) {
    const complete = done && !open;
    return (
      <section className={`bg-white rounded-[20px] border ${open ? "border-[#3669F6]" : "border-[#E3E8F0]"}`}>
        <div className="flex items-center gap-2 pr-3 md:pr-5">
          <button
            type="button"
            onClick={onToggle}
            aria-expanded={open}
            aria-controls={id}
            className="flex-1 min-w-0 min-h-[68px] pl-4 md:pl-5 flex items-center gap-3.5 text-left rounded-[20px] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#3669F6]"
          >
            <span
              className={`w-7 h-7 shrink-0 rounded-full flex items-center justify-center text-[13px] font-extrabold ${
                complete ? "bg-[#2F9E6E] text-white" : open ? "bg-[#3669F6] text-white" : "bg-[#EDF0F5] text-[#5B6272]"
              }`}
              aria-hidden="true"
            >
              {complete ? "✓" : step}
            </span>
            <span className="flex-1 min-w-0 flex flex-col gap-0.5">
              <span className="text-base font-extrabold text-[#14161C]">{title}</span>
              <span className="text-[13px] text-[#5B6272] truncate">{open ? "Editing" : summary}</span>
            </span>
            <span className="text-[13px] font-extrabold text-[#2451D6]">{open ? "Done" : "Edit"}</span>
          </button>
          {action}
        </div>
        <div id={id} className={`px-4 md:px-5 pb-5 pt-1 ${open ? "" : "hidden"}`}>
          {children}
        </div>
      </section>
    );
  }

  const pad = size === "sm" ? "px-5" : "px-4 md:px-6";
  const titleCls = `block font-bold text-gray-900 ${size === "sm" ? "text-sm" : "text-base"}`;
  return (
    <section className="bg-white rounded-2xl border border-gray-100 shadow-sm">
      {/* Phones: tap the header to collapse or expand */}
      <div className={`md:hidden flex items-center justify-between gap-3 ${pad}`}>
        <button
          type="button"
          onClick={onToggle}
          aria-expanded={open}
          aria-controls={id}
          className="flex-1 min-w-0 flex items-center justify-between gap-3 py-4 text-left rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
        >
          <span className="min-w-0">
            <span className={titleCls}>{title}</span>
            {!open && summary && <span className="block text-sm text-gray-500 truncate mt-0.5">{summary}</span>}
          </span>
          <svg
            width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
            strokeLinecap="round" strokeLinejoin="round"
            className={`shrink-0 text-gray-400 transition-transform motion-reduce:transition-none ${open ? "rotate-180" : ""}`}
            aria-hidden="true"
          >
            <path d="M6 9l6 6 6-6" />
          </svg>
        </button>
        {action}
      </div>

      {/* Tablet and up: a normal heading, nothing to toggle */}
      <div className={`hidden md:flex items-center justify-between gap-3 pt-6 pb-3 ${pad}`}>
        <h2 className={titleCls}>{title}</h2>
        {action}
      </div>

      <div id={id} className={`${pad} pb-5 md:pb-6 pt-1 ${open ? "" : "hidden md:block"}`}>
        {children}
      </div>
    </section>
  );
}
