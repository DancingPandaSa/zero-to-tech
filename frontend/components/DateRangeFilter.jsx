import { useId } from "react";

export default function DateRangeFilter({ startDate, endDate, minDate, maxDate, onChange }) {
    const invalidRange = Boolean(startDate && endDate && startDate > endDate);
    // The error is linked to both fields, so returning to a field says why it is invalid, not only that it is.
    const errorId = useId();
    const describedBy = invalidRange ? errorId : undefined;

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
                    aria-describedby={describedBy}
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
                    aria-describedby={describedBy}
                />
            </label>
            <button type="button" className="cartoon-button cartoon-button--primary" onClick={() => onChange({ startDate: minDate, endDate: maxDate })}>
                All dates
            </button>
            {invalidRange && <p id={errorId} role="alert" className="date-range-filter__error">The start date must not be later than the end date.</p>}
        </fieldset>
    );
}
