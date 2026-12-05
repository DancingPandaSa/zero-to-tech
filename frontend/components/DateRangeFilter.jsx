export default function DateRangeFilter({ startDate, endDate, minDate, maxDate, onChange }) {
    const invalidRange = Boolean(startDate && endDate && startDate > endDate);

    return (
        <fieldset className="date-range-filter">
            <legend>Date range (inclusive)</legend>
            <label>
                Start date
                <input
                    type="date"
                    value={startDate}
                    min={minDate}
                    max={maxDate}
                    onChange={(event) => onChange({ startDate: event.target.value, endDate })}
                    aria-invalid={invalidRange}
                />
            </label>
            <label>
                End date
                <input
                    type="date"
                    value={endDate}
                    min={minDate}
                    max={maxDate}
                    onChange={(event) => onChange({ startDate, endDate: event.target.value })}
                    aria-invalid={invalidRange}
                />
            </label>
            <button type="button" onClick={() => onChange({ startDate: minDate, endDate: maxDate })}>
                All dates
            </button>
            {invalidRange && <p role="alert">The start date must not be later than the end date.</p>}
        </fieldset>
    );
}
