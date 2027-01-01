/** Names of the picture modes. HDR and Dolby Vision have their own modes with the same names in the TV's menu:
 *  "hdrGame" and "dolbyHdrGame" are called as "game", "hdrStandard" as "normal". */
export function modeNames(names) {
  const all = { ...names };
  for (const prefix of ['hdr', 'dolbyHdr'])
    for (const [k, v] of Object.entries({ ...names, standard: names.normal })) all[prefix + k[0].toUpperCase() + k.slice(1)] = v;
  return all;
}
