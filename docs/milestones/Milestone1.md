# MeDBia — Milestone 1 Summary and Reflection

## Project Overview

MeDBia is a personal media catalog and collection manager designed to organize video games, books, films, television shows, podcasts, and other types of media. The goal of the project is to provide a shared media catalog while allowing individual users to maintain their own collections, track their progress, and create custom media classifications.

## Work Completed

During Milestone 1, I designed and implemented the initial relational database using SQLite. The database consists of 14 tables covering users, media, creators, genres, personal catalogs, custom media attributes, collections, and relationships between media items.

I established the relationships between these tables using primary keys, foreign keys, unique constraints, and indexes. I also implemented custom media types, allowing users to create their own classifications or import independent copies of public types created by other users.

An important part of the design was implementing soft deletion, which preserves records and their associated information instead of immediately removing them. I also created database triggers to enforce rules that cannot be handled by ordinary constraints alone.

I used DBeaver Community to execute SQL scripts, inspect the database structure, and test its integrity. I also created an entity-relationship diagram and documented the database design in a dedicated specification.

## What I Learned

This milestone helped me better understand relational database design, particularly how to organize data into related tables while minimizing duplication. I learned how primary keys and foreign keys maintain relationships and how constraints and indexes help protect data integrity and improve query efficiency.

One of the most valuable things I learned was how **database triggers** work. A trigger is a database operation that executes automatically when a specified event occurs, such as inserting, updating, or deleting a record. Triggers are especially useful for enforcing rules involving multiple tables.

For example, MeDBia uses triggers to ensure that users can only select media types they own or that are globally available. Other triggers validate that personal attribute values belong to the media type selected by the user.

I also gained experience identifying and correcting database integrity issues through testing. Overall, this milestone strengthened my understanding of relational databases and provided a solid foundation for the application's future development.
