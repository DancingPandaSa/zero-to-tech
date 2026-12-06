export default function DateRangeFilter({ startDate, endDate, minDate, maxDate, onChange }) {
    const invalidRange = Boolean(startDate && endDate && startDate > endDate);

    return (
        <fieldset className="date-range-filter">
            <legend>Date range (inclusive)</legend>
            <label className="cartoon-field">
                Start date
                <input
                    type="date"
                    className="cartoon-input"
                    value={startDate}
                    min={minDate}
                    max={maxDate}
                    onChange={(event) => onChange({ startDate: event.target.value, endDate })}
                    aria-invalid={invalidRange}
                />
            </label>
            <label className="cartoon-field">
                End date
                <input
                    type="date"
                    className="cartoon-input"
                    value={endDate}
                    min={minDate}
                    max={maxDate}
                    onChange={(event) => onChange({ startDate, endDate: event.target.value })}
                    aria-invalid={invalidRange}
                />
            </label>
            <button type="button" className="cartoon-button cartoon-button--primary" onClick={() => onChange({ startDate: minDate, endDate: maxDate })}>
                All dates
            </button>
            {invalidRange && <p role="alert" className="date-range-filter__error">The start date must not be later than the end date.</p>}
        </fieldset>
    );
}
