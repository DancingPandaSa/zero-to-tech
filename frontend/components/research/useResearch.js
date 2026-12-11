"use client";
import { useEffect, useState } from "react";
import { getResearchLab } from "../../lib/api.js";

export function useResearch(section, query = {}) {
    const key = JSON.stringify(query);
    const [state, setState] = useState({ loading: true });
    useEffect(() => {
        let active = true;
        setState({ loading: true });
        const timer = setTimeout(() => getResearchLab(section, JSON.parse(key)).then(
            result => active && setState({ result }), error => active && setState({ error })), 120);
        return () => { active = false; clearTimeout(timer); };
    }, [section, key]);
    return state;
}
