# Milestone 2

## Project Overview

The second milestone of MeDBia focused on developing the application's core functionality and turning the database designed during Milestone 1 into a usable desktop application. The project uses Python, PySide6, SQLAlchemy, and SQLite.

The main objective was to build the features needed to manage a personal media library, including adding, editing, organizing, and deleting media. I also expanded the database functionality to support these features and developed a graphical interface through which users can interact with their data.

## Work Completed

During this milestone, I implemented the core services and graphical interface for managing media and related information.

The completed functionality includes:

- **Media management:** Users can add, edit, and delete media entries, as well as manage their creators and genres.
- **Creator management:** Users can add, edit, and delete creators and assign multiple creators to media entries with different roles.
- **Genre management:** Users can create, edit, and delete genres and associate multiple genres with individual media entries.
- **Collections:** Users can create and manage collections and add or remove media from them.
- **Wishlist:** Users can mark media as wishlisted and filter their library to display wishlist entries.
- **Recently Deleted:** A centralized page allows users to view deleted media, creators, genres, and collections. Entries can be restored or permanently deleted.
- **Data persistence:** The application stores its information in SQLite, allowing data to remain available after the application closes and reopens.
- **Date and time handling:** Timestamps are stored in UTC and converted to the user's local time for display.

I also expanded the database schema to support deletion timestamps for additional entities and implemented triggers to maintain those timestamps automatically.

On the programming side, I organized the application into separate database, service, model, and user-interface packages. I also created automated unit tests for the service layer to verify database operations and important edge cases.

## What I Learned

This milestone helped me develop a better understanding of how to structure a larger Python application. I learned how to separate database operations from application logic and the graphical interface by using service modules. This makes the code easier to maintain, test, and expand.

I gained more experience with SQLAlchemy, particularly when writing queries involving multiple tables, joins, subqueries, and aggregate functions. I also learned more about using transactions to ensure that operations involving multiple database changes either complete successfully or are rolled back.

Working with PySide6 introduced me to signals and slots, dialog management, layouts, and refreshing interface elements when underlying data changes.

Another important area of learning was automated testing. I developed unit tests using Python's `unittest` framework and learned how to test database operations using isolated test databases. This allowed me to verify functionality without relying on or modifying the application's actual database.

## Challenges Faced

One of the more challenging aspects of this milestone was implementing permanent deletion while maintaining referential integrity. Since several tables reference media and other shared records, deleting an entry requires carefully considering its relationships. For example, permanently deleting a user's media entry should not remove the underlying media record if another user still references it.

Another challenge was implementing the Recently Deleted functionality consistently across different entity types. Each type has its own restoration and permanent deletion requirements, so I needed to organize the service functions and interface logic to handle them appropriately.

I also encountered challenges with database triggers, especially when maintaining deletion timestamps and handling restoration. I had to account for situations where restoring an entry could violate a uniqueness constraint if another active record already used the same name.

Finally, connecting the different parts of the application required careful attention to refreshing pages, keeping the interface synchronized with database changes, and ensuring that the individual services worked correctly together.

## Goals for the Final Milestone

The final milestone will focus on polishing the application, improving its presentation, and preparing it for submission.

My main goals are:

- Implement the remaining Settings functionality.
- Review and improve the graphical interface for consistency and usability.
- Prepare a clean demonstration database containing realistic sample media, creators, genres, and collections.
- Review and expand the project documentation, including database relationships and application functionality.
- Perform additional testing to identify and resolve remaining bugs or edge cases.
- Review the project structure and code for consistency and maintainability.
- Ensure the application can be set up and run easily by someone downloading the project for the first time.

By the end of the final milestone, I want MeDBia to be a polished and functional application that demonstrates the database design and programming concepts developed throughout the project.