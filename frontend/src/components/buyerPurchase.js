export const PAYMENT_PLANS = {
  booking: "booking_plus_full",
  online: "full",
};

export function purchaseKeys(userId, mode) {
  if (!Object.hasOwn(PAYMENT_PLANS, mode)) {
    throw new Error("Invalid purchase mode.");
  }

  const suffix = `${userId}_${mode}`;

  return {
    cart: `millet_buyer_cart_v3_${suffix}`,
    pending: `millet_buyer_order_v3_${suffix}`,
    mode: `millet_buyer_mode_v3_${userId}`,
  };
}

function read(storage, key, fallback) {
  try {
    return JSON.parse(storage.getItem(key)) ?? fallback;
  } catch {
    return fallback;
  }
}

export function modeForPlan(plan) {
  return plan === PAYMENT_PLANS.booking ? "booking" : "online";
}

export function initialPurchaseMode(storage, userId) {
  const value = storage.getItem(
    purchaseKeys(userId, "booking").mode,
  );

  return value === "online" ? "online" : "booking";
}

export function migratePurchaseDrafts(storage, userId) {
  const marker = `millet_buyer_drafts_v3_${userId}`;

  if (storage.getItem(marker) === "done") {
    return;
  }

  const legacyPending = read(
    storage,
    `millet_buyer_order_v2_${userId}`,
    null,
  );

  const legacyCart = read(
    storage,
    `millet_buyer_cart_v2_${userId}`,
    [],
  );

  // Keep an older pending request's payment plan and request key unchanged.
  const mode = legacyPending
    ? modeForPlan(legacyPending.payment_plan)
    : "booking";

  const keys = purchaseKeys(userId, mode);

  if (
    storage.getItem(keys.cart) === null &&
    Array.isArray(legacyCart)
  ) {
    storage.setItem(keys.cart, JSON.stringify(legacyCart));
  }

  if (
    legacyPending &&
    storage.getItem(keys.pending) === null
  ) {
    storage.setItem(
      keys.pending,
      JSON.stringify(legacyPending),
    );
  }

  if (storage.getItem(keys.mode) === null) {
    storage.setItem(keys.mode, mode);
  }

  // Mark complete only after the draft migration succeeds.
  storage.setItem(marker, "done");
}

export function bookingFeePreview(amount) {
  if (amount <= 0) {
    return 0;
  }

  return Math.max(
    0.01,
    Math.round((amount * 0.30 + Number.EPSILON) * 100) / 100,
  );
}
