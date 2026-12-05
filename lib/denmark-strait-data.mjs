export const chapters = [
    {minute: 0, title: '海峡相遇', text: '胡德与威尔士亲王在清晨接近德舰。两支纵队中，胡德与欧根亲王各自领航。'},
    {minute: 3, title: '双方交火', text: '英舰先开火，德国两舰随后还击。海面上的烟与水柱陆续遮住舰影。'},
    {minute: 7, title: '胡德甲板起火', text: '胡德号艇甲板附近出现火势。此时两支纵队仍在海峡中交错接近。'},
    {minute: 10, title: '胡德沉没', text: '胡德号发生猛烈爆炸，随后迅速沉没。威尔士亲王绕过沉没海域。'},
    {minute: 14, title: '威尔士亲王脱离', text: '受创的威尔士亲王转向脱离。远处留下胡德号沉没处的烟柱。'},
];

export const endMinute = chapters.at(-1).minute;

// Coordinates and headings are compressed visual staging, in metres and degrees.
// Positive z is south. The bow points in local +z.
export const ships = {
    hood: {name: '胡德', english: 'HMS Hood', side: 'british', length: 262, beam: 32,
        route: [[0, 242, 172, -146], [7, 63, -82, -146], [10, -38, -217, -143], [14, -38, -217, -143]]},
    wales: {name: '威尔士亲王', english: 'HMS Prince of Wales', side: 'british', length: 227, beam: 31,
        route: [[0, 416, 434, -146], [7, 226, 156, -146], [10, 141, 13, -155], [12, 111, -72, -224], [14, 266, 105, -307]]},
    eugen: {name: '欧根亲王', english: 'Prinz Eugen', side: 'german', length: 212, beam: 22,
        route: [[0, -430, -449, -62], [7, -635, -339, -62], [14, -904, -196, -62]]},
    bismarck: {name: '俾斯麦', english: 'Bismarck', side: 'german', length: 251, beam: 36,
        route: [[0, -104, -525, -62], [7, -339, -394, -62], [14, -622, -255, -62]]},
};

export function formatClock(minute) {
    const seconds = (5 * 60 + 50) * 60 + Math.floor(minute * 60 + 0.0001);
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor(seconds / 60) % 60;
    return `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}`;
}

export function shipPose(ship, minute) {
    const clock = Math.max(0, Math.min(endMinute, minute));
    const end = ship.route.findIndex(([time]) => time >= clock);
    const next = ship.route[Math.max(1, end)];
    const prev = ship.route[Math.max(0, end - 1)];
    const amount = (clock - prev[0]) / (next[0] - prev[0]);
    const lerp = (a, b) => a + (b - a) * amount;
    return {
        x: lerp(prev[1], next[1]),
        z: lerp(prev[2], next[2]),
        heading: lerp(prev[3], next[3]) * Math.PI / 180,
    };
}
