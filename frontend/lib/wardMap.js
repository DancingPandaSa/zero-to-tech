// Infection Map counts (presentation helper). Input: one ward { rooms: [{ beds: [{ status }] }] } and the
// status list. Output: { total, occupied, byStatus: { <status id>: n } } with every status present (0 if none),
// so a missing category shows as 0 beds rather than disappearing.
export function wardCounts(ward, statuses) {
    if (!ward || !Array.isArray(ward.rooms)) throw new Error("wardCounts: ward.rooms is required");
    const byStatus = Object.fromEntries(statuses.map((s) => [s.id, 0]));
    let total = 0;
    for (const room of ward.rooms) {
        for (const bed of room.beds) {
            if (!(bed.status in byStatus)) throw new Error(`wardCounts: unknown status "${bed.status}" for ${bed.id}`);
            byStatus[bed.status] += 1;
            total += 1;
        }
    }
    return { total, occupied: total - (byStatus.empty ?? 0), byStatus };
}
