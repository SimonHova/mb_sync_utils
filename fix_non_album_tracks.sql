START TRANSACTION;

-- 0. Dynamically resolve the master album and disk IDs
SET @master_album_id = (
    SELECT MIN(id)
    FROM album
    WHERE name = '[non-album tracks]'
);

SET @master_disk_id = (
    SELECT MIN(id)
    FROM album_disk
    WHERE album_id = @master_album_id
);

-- 1. Move all songs from duplicate '[non-album tracks]' albums into the master album & disk
UPDATE song s
JOIN album a ON s.album = a.id
SET s.album = @master_album_id,
    s.album_disk = @master_disk_id
WHERE a.name = '[non-album tracks]'
  AND a.id != @master_album_id
  AND @master_album_id IS NOT NULL
  AND @master_disk_id IS NOT NULL;

-- 2. Move any remaining songs already on the master album onto the master disk
UPDATE song
SET album_disk = @master_disk_id
WHERE album = @master_album_id
  AND (album_disk != @master_disk_id OR album_disk IS NULL)
  AND @master_album_id IS NOT NULL
  AND @master_disk_id IS NOT NULL;

-- 3. Delete duplicate album_disk rows (including any extra disks on the master album)
DELETE ad
FROM album_disk ad
JOIN album a ON ad.album_id = a.id
WHERE a.name = '[non-album tracks]'
  AND ad.id != @master_disk_id
  AND @master_album_id IS NOT NULL
  AND @master_disk_id IS NOT NULL;

-- 4. Delete the duplicate album rows
DELETE FROM album
WHERE name = '[non-album tracks]'
  AND id != @master_album_id
  AND @master_album_id IS NOT NULL
  AND @master_disk_id IS NOT NULL;

-- 5. Update cached stats on the master album
UPDATE album a
SET
    song_count = (SELECT COUNT(*) FROM song WHERE album = a.id),
    time = (SELECT COALESCE(SUM(time), 0) FROM song WHERE album = a.id),
    song_artist_count = (SELECT COUNT(DISTINCT artist) FROM song WHERE album = a.id)
WHERE a.id = @master_album_id
  AND @master_album_id IS NOT NULL
  AND @master_disk_id IS NOT NULL;

-- 6. Update cached stats on the master album_disk
UPDATE album_disk ad
SET
    song_count = (SELECT COUNT(*) FROM song WHERE album_disk = ad.id),
    time = (SELECT COALESCE(SUM(time), 0) FROM song WHERE album_disk = ad.id)
WHERE ad.id = @master_disk_id
  AND @master_album_id IS NOT NULL
  AND @master_disk_id IS NOT NULL;

-- 7. Explicitly save the changes
COMMIT;
