export const rolePermissions = {

    director: [
        "dashboard:read",
        "map:read",
        "ai:ask",
        "report:export"
    ],

    infection_control: [
        "dashboard:read",
        "map:read",
        "ai:ask",
        "report:export"
    ],

    head_nurse: [
        "dashboard:read",
        "map:read",
        "ai:ask"
    ],

    nurse: [
        "dashboard:read",
        "map:read"
    ],

    it_admin: [
        "users:manage",
        "roles:manage",
        "system:manage"
    ]

};

export function hasPermission(role, permission) {

    const permissions = rolePermissions[role] || [];

    return permissions.includes(permission);

}