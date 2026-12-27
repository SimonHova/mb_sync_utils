def find_missing_releases(mb_client, amp_conn, collection_id, limit=100, offset=0):
    """Collect missing IDs before any removals can shift the next page's offset."""
    missing = []
    seen = set()
    total = None
    while total is None or offset < total:
        page = mb_client.get_releases_in_collection(
            collection=collection_id, limit=limit, offset=offset
        )['collection']
        count = page['release-count']
        releases = page['release-list']
        if total is not None and count != total:
            raise ValueError("MusicBrainz collection changed during sync")
        total = count
        if not releases and offset < total:
            raise ValueError("Incomplete MusicBrainz collection page")

        for release in releases:
            release_id = release['id']
            if not release_id or release_id in seen:
                raise ValueError("Missing or duplicate release ID in MusicBrainz collection")
            seen.add(release_id)
            matches = amp_conn.advanced_search([['mbid_album', 4, release_id]])
            # The Ampache client returns False on request failure, not an empty result.
            if matches is False or matches is None:
                raise RuntimeError("Ampache search failed for release " + release_id)
            if len(matches) == 0:
                missing.append(release_id)

        offset += len(releases)

    return missing
