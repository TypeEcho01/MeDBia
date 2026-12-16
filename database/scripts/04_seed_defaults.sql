-- ============================================================
-- MeDBia - Default Data
-- ============================================================

-- Adds global default MediaTypes, Genres, and RelationshipTypes.
-- No default Creators are included yet.
--
-- Run after 01_create_tables.sql, 02_create_indexes.sql,
-- and 03_create_triggers.sql.

PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;


-- ============================================================
-- Global Media Types
-- ============================================================

INSERT INTO MediaTypes
(
    UserID,
    Name,
    Description,
    IsPublic,
    CreatedAt,
    UpdatedAt
)
SELECT
    NULL,
    defaults.Name,
    defaults.Description,
    0,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
FROM
(
    SELECT 'Video Game' AS Name, 'Interactive video games.' AS Description
    UNION ALL SELECT 'Book', 'Written and published books.'
    UNION ALL SELECT 'Movie', 'Feature films and other movies.'
    UNION ALL SELECT 'Television Show', 'Television series and shows.'
    UNION ALL SELECT 'Podcast', 'Podcast series and episodes.'
    UNION ALL SELECT 'Song', 'Individual musical compositions and recordings.'
    UNION ALL SELECT 'Music Album', 'Music albums and collections of songs.'
    UNION ALL SELECT 'Video', 'Standalone video content and recordings.'
    UNION ALL SELECT 'Music Video', 'Videos accompanying songs or featuring musical performances.'
    UNION ALL SELECT 'Audiobook', 'Books presented in recorded audio format.'
) AS defaults
WHERE NOT EXISTS
(
    SELECT 1
    FROM MediaTypes
    WHERE MediaTypes.UserID IS NULL
      AND MediaTypes.Name = defaults.Name
      AND MediaTypes.IsDeleted = 0
);


-- ============================================================
-- Global Media Type Attributes
-- ============================================================

WITH defaults (MediaTypeName, Name, Description, DataType, DisplayOrder) AS
(
    VALUES
        -- Video Game
        ('Video Game', 'Platform', 'Platform the game is available on.', 'TEXT', 1),
        ('Video Game', 'Developer', 'Studio or individual that developed the game.', 'TEXT', 2),
        ('Video Game', 'Publisher', 'Company responsible for publishing the game.', 'TEXT', 3),
        ('Video Game', 'Engine', 'Game engine used to develop the game.', 'TEXT', 4),
        ('Video Game', 'Multiplayer', 'Whether the game supports multiplayer.', 'BOOLEAN', 5),

        -- Book
        ('Book', 'ISBN', 'International Standard Book Number.', 'TEXT', 1),
        ('Book', 'Page Count', 'Total number of pages.', 'INTEGER', 2),
        ('Book', 'Publisher', 'Company responsible for publishing the book.', 'TEXT', 3),
        ('Book', 'Language', 'Language the book is written in.', 'TEXT', 4),
        ('Book', 'Edition', 'Edition or version of the book.', 'TEXT', 5),

        -- Movie
        ('Movie', 'Runtime', 'Runtime in minutes.', 'INTEGER', 1),
        ('Movie', 'Content Rating', 'Age or content classification.', 'TEXT', 2),
        ('Movie', 'Studio', 'Production studio.', 'TEXT', 3),
        ('Movie', 'Original Language', 'Language in which the movie was originally produced.', 'TEXT', 4),

        -- Television Show
        ('Television Show', 'Season Count', 'Total number of seasons.', 'INTEGER', 1),
        ('Television Show', 'Episode Count', 'Total number of episodes.', 'INTEGER', 2),
        ('Television Show', 'Network', 'Original television network.', 'TEXT', 3),
        ('Television Show', 'Streaming Service', 'Streaming service where the show is available.', 'TEXT', 4),

        -- Podcast
        ('Podcast', 'Episode Count', 'Total number of episodes.', 'INTEGER', 1),
        ('Podcast', 'Publisher', 'Publisher or production company.', 'TEXT', 2),
        ('Podcast', 'Language', 'Primary language of the podcast.', 'TEXT', 3),
        ('Podcast', 'Release Schedule', 'Typical episode release schedule.', 'TEXT', 4),

        -- Song
        ('Song', 'ISRC', 'International Standard Recording Code.', 'TEXT', 1),
        ('Song', 'Duration', 'Duration in seconds.', 'INTEGER', 2),
        ('Song', 'Record Label', 'Record label that released the recording.', 'TEXT', 3),
        ('Song', 'Language', 'Primary language of the song.', 'TEXT', 4),

        -- Music Album
        ('Music Album', 'Record Label', 'Record label that released the album.', 'TEXT', 1),
        ('Music Album', 'Track Count', 'Total number of tracks.', 'INTEGER', 2),
        ('Music Album', 'Duration', 'Total duration in seconds.', 'INTEGER', 3),
        ('Music Album', 'Album Type', 'Album classification, such as studio, live, or compilation.', 'TEXT', 4),

        -- Video
        ('Video', 'Duration', 'Duration in seconds.', 'INTEGER', 1),
        ('Video', 'Resolution', 'Video resolution, such as 1920x1080 or 3840x2160.', 'TEXT', 2),
        ('Video', 'Platform', 'Platform where the video is published or hosted.', 'TEXT', 3),

        -- Music Video
        ('Music Video', 'Duration', 'Duration in seconds.', 'INTEGER', 1),
        ('Music Video', 'Record Label', 'Record label associated with the release.', 'TEXT', 2),
        ('Music Video', 'Resolution', 'Video resolution, such as 1920x1080 or 3840x2160.', 'TEXT', 3),

        -- Audiobook
        ('Audiobook', 'ISBN', 'International Standard Book Number, when available.', 'TEXT', 1),
        ('Audiobook', 'Narrator', 'Person or people narrating the audiobook.', 'TEXT', 2),
        ('Audiobook', 'Publisher', 'Publisher responsible for the audiobook.', 'TEXT', 3),
        ('Audiobook', 'Duration', 'Total duration in seconds.', 'INTEGER', 4),
        ('Audiobook', 'Language', 'Language of the audiobook.', 'TEXT', 5)
)
INSERT INTO MediaTypeAttributes
(
    MediaTypeID,
    Name,
    Description,
    DataType,
    IsRequired,
    DisplayOrder
)
SELECT
    MT.MediaTypeID,
    defaults.Name,
    defaults.Description,
    defaults.DataType,
    0,
    defaults.DisplayOrder
FROM defaults
JOIN MediaTypes AS MT
    ON MT.Name = defaults.MediaTypeName
   AND MT.UserID IS NULL
   AND MT.IsDeleted = 0
WHERE NOT EXISTS
(
    SELECT 1
    FROM MediaTypeAttributes AS existing
    WHERE existing.MediaTypeID = MT.MediaTypeID
      AND existing.Name = defaults.Name
      AND existing.IsDeleted = 0
);


-- ============================================================
-- Global Relationship Types
-- ============================================================

INSERT INTO RelationshipTypes
(
    Name,
    Description
)
SELECT
    defaults.Name,
    defaults.Description
FROM
(
    SELECT 'Sequel' AS Name, 'A continuation of an earlier work.' AS Description
    UNION ALL SELECT 'Prequel', 'A work set before the events of another work.'
    UNION ALL SELECT 'Remake', 'A new version of an existing work.'
    UNION ALL SELECT 'Remaster', 'An improved or remastered version of an existing work.'
    UNION ALL SELECT 'Adaptation', 'A work adapted from another work or source.'
    UNION ALL SELECT 'Spin-off', 'A work derived from an existing work or series.'
    UNION ALL SELECT 'Part of Series', 'A work belonging to the same series as another work.'
    UNION ALL SELECT 'Track On', 'A song included on a music album.'
    UNION ALL SELECT 'Alternate Version Of', 'An alternate version of another song.'
    UNION ALL SELECT 'Cover Of', 'A new performance or recording of another song.'
    UNION ALL SELECT 'Sampled From', 'A song that uses a sample from another recording.'
    UNION ALL SELECT 'Remix Of', 'A remixed version of another song.'
    UNION ALL SELECT 'Part Of Compilation', 'An album included in a compilation.'
    UNION ALL SELECT 'Live Version Of', 'A live recording or performance of another song.'
) AS defaults
WHERE NOT EXISTS
(
    SELECT 1
    FROM RelationshipTypes
    WHERE RelationshipTypes.Name = defaults.Name
      AND RelationshipTypes.IsDeleted = 0
);


-- ============================================================
-- Global Genres
-- ============================================================

INSERT INTO Genres
(
    Name,
    Description
)
SELECT
    defaults.Name,
    defaults.Description
FROM
(
    -- General genres
    SELECT 'Action' AS Name, 'Action-oriented works.' AS Description
    UNION ALL SELECT 'Adventure', 'Adventure-focused works.'
    UNION ALL SELECT 'Comedy', 'Humorous or comedic works.'
    UNION ALL SELECT 'Drama', 'Drama-focused works.'
    UNION ALL SELECT 'Fantasy', 'Works involving fantastical elements.'
    UNION ALL SELECT 'Horror', 'Works intended to create fear or suspense.'
    UNION ALL SELECT 'Mystery', 'Works centered on mysteries or investigations.'
    UNION ALL SELECT 'Romance', 'Works centered on romantic relationships.'
    UNION ALL SELECT 'Science Fiction', 'Works involving science fiction concepts.'
    UNION ALL SELECT 'Thriller', 'Works focused on suspense and tension.'
    UNION ALL SELECT 'Documentary', 'Nonfiction and documentary works.'
    UNION ALL SELECT 'Historical', 'Works based on historical periods or events.'
    UNION ALL SELECT 'Crime', 'Works involving crime and criminal activity.'
    UNION ALL SELECT 'Family', 'Works intended for family audiences.'
    UNION ALL SELECT 'Animation', 'Works presented through animation.'

    -- Video game genres
    UNION ALL SELECT 'Role-Playing', 'Role-playing games.'
    UNION ALL SELECT 'Simulation', 'Games that simulate real or fictional activities.'
    UNION ALL SELECT 'Strategy', 'Games focused on strategic decision-making.'
    UNION ALL SELECT 'Sports', 'Games based on sports.'
    UNION ALL SELECT 'Puzzle', 'Games focused on solving puzzles.'
    UNION ALL SELECT 'Platformer', 'Games focused on platform-based movement.'
    UNION ALL SELECT 'Shooter', 'Games centered on ranged combat.'
    UNION ALL SELECT 'Fighting', 'Games centered on direct combat.'
    UNION ALL SELECT 'Survival', 'Games focused on survival mechanics.'
    UNION ALL SELECT 'Sandbox', 'Games emphasizing open-ended gameplay.'

    -- Book genres
    UNION ALL SELECT 'Biography', 'Accounts of another person’s life.'
    UNION ALL SELECT 'Autobiography', 'Accounts of the author’s own life.'
    UNION ALL SELECT 'Self-Help', 'Books focused on personal improvement.'
    UNION ALL SELECT 'Philosophy', 'Books exploring philosophical ideas.'
    UNION ALL SELECT 'Poetry', 'Poetic works.'
    UNION ALL SELECT 'Thriller Fiction', 'Fiction focused on suspense and tension.'
    UNION ALL SELECT 'Young Adult', 'Books primarily written for young adult readers.'
    UNION ALL SELECT 'Children''s', 'Books primarily written for children.'

    -- Music genres
    UNION ALL SELECT 'Pop', 'Popular music.'
    UNION ALL SELECT 'Rock', 'Rock music.'
    UNION ALL SELECT 'Hip-Hop', 'Hip-hop music.'
    UNION ALL SELECT 'Rap', 'Rap music.'
    UNION ALL SELECT 'R&B', 'Rhythm and blues music.'
    UNION ALL SELECT 'Soul', 'Soul music.'
    UNION ALL SELECT 'Jazz', 'Jazz music.'
    UNION ALL SELECT 'Blues', 'Blues music.'
    UNION ALL SELECT 'Country', 'Country music.'
    UNION ALL SELECT 'Classical', 'Classical music.'
    UNION ALL SELECT 'Electronic', 'Electronic music.'
    UNION ALL SELECT 'Folk', 'Folk music.'
    UNION ALL SELECT 'Metal', 'Metal music.'
    UNION ALL SELECT 'Punk', 'Punk music.'
    UNION ALL SELECT 'Reggae', 'Reggae music.'
    UNION ALL SELECT 'Gospel', 'Gospel music.'
    UNION ALL SELECT 'Soundtrack', 'Music composed or compiled for other media.'

    -- Podcast genres
    UNION ALL SELECT 'News', 'News and current events.'
    UNION ALL SELECT 'True Crime', 'Nonfiction accounts of criminal cases.'
    UNION ALL SELECT 'Education', 'Educational and instructional content.'
    UNION ALL SELECT 'Business', 'Business and entrepreneurship.'
    UNION ALL SELECT 'Technology', 'Technology and computing.'
    UNION ALL SELECT 'Health and Fitness', 'Health, wellness, and fitness.'
    UNION ALL SELECT 'Society and Culture', 'Society, culture, and social topics.'
    UNION ALL SELECT 'History', 'Historical topics and events.'
) AS defaults
WHERE NOT EXISTS
(
    SELECT 1
    FROM Genres
    WHERE Genres.Name = defaults.Name
      AND Genres.IsDeleted = 0
);


-- ============================================================
-- End of Default Data
-- ============================================================

COMMIT;
