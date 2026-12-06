# Development Log
## Nov 17
- Initial project boostrap.
- Layout determined
- Initial README entries
- Initial requirements,gitignore & dockerignore files
- Sources: Wek 5&6 Course material

## Nov 19
- In additiont to access_token, successful login should also return refresh_token and expires_at
- Database should be read from the volume rather than known file path
- Hash password before storing it
- Foreign keys in mathing posts/comments/reactions to users
- Topics will be prepopulated in the database because they are fixed
- created_at: Unix timestamp, so that the caller can display it in the local timestamp, compared to sending it in server's timestamp
- post status stored as an int to save space, then int enum used to decode it to string for clients
- No reactions on comments themselves
- Stripped down details of a user to be appended in Posts and Comments responses: UserSimple
- Seeding the default topics during application startup if they don't already exist in the DB, Can we feed this through the config file?  raise the same exception to terminate startup if issues seeding
- One-to-Many (e.g., User → Posts) foreign key
- we store topics as actual values to reduce query times by avoiding joining
-  increase or decrease this like and dislike counts in a transction but store value in posts table to reduce joins
- likes & dislikes tables: Ensure a combination of author_id x post_id is unique by marking the two fields as primary keys

## Nov 21
- Remove topic strings from posts table: we can retrieve the strings when fetching data. This allow us to normalize the data better and avoid wrong id-name matching of topics.
- Send topics as a list of strings, validation happens on server before inserting into post->topics table.
- Topic and status can be passed as optionals query params: /posts?topic=Tech&status=1
- TODO: Add returning of comments with posts

##  Nov 23/24
- Implemented the put reaction endpoint.
- When putting a reactinon, also update the status of the post if it has expired, making next checks faster.
- We store reaction value as  "like"/"dislike".
- We add a constraint to prevent invalid values from being inserted into the database
- Add updated_at to the reaction table to track when the reaction was made/updated

## Nov 25
- Unify all timestamps in UTC
- Fix missing filtering logic on status in GET /posts endpoint
- Change the post status to string to make comparison and API uniform
- Fix missing check to block authors reacting to their posts
- Change timestamps from Unix to AwareDateTime to store all timestamps in UTC

## Nov 25
- Add most-liked endpoint
- Remove the UserSimple class and use UserResponse directly. This is to reduce the data manipulation needed after query responses.


## Nov 26
- Enforce authentication on all endpoints except register, login and health
- Remove profile endpoints
- Add missing relationships and foreign keys
- Fix GET /posts logic and add each post's comments in the response
- Fix GET /posts/{post_id} logic to add the comments

## Nov 26 - Manual debugging using /docs
- Remove transaction in POST /posts. The session already has a transaction open (get_current_user queried through it) so we commit/rollback explicitly instead of using db.begin().
- Fix missing relatioships in the models
- Fix issue when inserting into PostTopics where we were passing the object instead of the id
- Fix different timestamp formats in different routes to timezeone-aware timestamp
- Post no longer has a topics column, so I added a read-only topics property that reads topic names through post_topics
- Minor bugs in get_post calling first() on a single post
- Minor if statement bug in comment and reaction routes rejecting every post with 404
- Field(gt=datetime.now(...)), was being is evaluated once at import(server start time), fix it to be evaluated on every request


## Nov 27
- Add test auth endpoints - samples taken from Lecture 4 lab 
- Minor fixes in schemas(likes_count and dislikes_count) to replace Field(min=0) as pydantic ignores it
- fix warnings in httpx by upgrading to httpx2
- Added .vscode config to run tests from vscode console, see https://code.visualstudio.com/docs/python/testing
- Added explicit 200 status code in login



## Dec 4
- Start posts tests, references: Lesson 3
- Move common rules to rules.py for easy testability
- Database for testing: https://sqlmodel.tiangolo.com/tutorial/fastapi/tests/
- https://stackoverflow.com/a/75466912,  Retrieved 2026-12-04
- Update Models to add Mapped to fix Pylance type mismatch warnings.
- Rewrote Models using the declarative mapping to fix type mismatch warnings
- Add TestClock and RealClock and refactor methods to use the clock parameters

## Dec 5
- Continue work on TC04+
- Add fixture to pass authenticated users to tests to be reused
- Fixed models still using real clock instead controllable clock
- Fixed bug in application.py to use passed in engine  in create_app instead gloabl engine and SessionLocal

## Dec 5
- Break down the tests into individual functions from one function
- Update auth tests to use controllable clock
- Add rules.py for pure logic functions
- Update posts to use rules functions
- Move the reaction transition logic to rules.py and test it independently.
- Add a new test for repeated and switched reactions.


## Dec 5
- Add extra missing tests from the assignment:
    - incorrect login
    - duplicate and incorrect registration
    - invalid and expired token
    - invalid post past expiry
    - missing post try comment
    - empty comment rejects
    - multitopic posts
    - ranking ties returns lowest id

## Dec 6
- Added the Dockerfile and tested it locally, references Class 6
- Move database to mounted volume outside container
- Fix errors in models caused by forward referencing without the types being quoted, see https://docs.sqlalchemy.org/en/21/orm/basic_relationships.html#declarative-vs-imperative-forms
- Updated README


### Dec 6
- Test Kubernetes manifests and test it locally with minikube and kind(https://kind.sigs.k8s.io/)
- References: Lesson 7
- Add recreate strategy, ref: https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#strategy
- Add a PersistentVolume and PVC as documented: https://kubernetes.io/docs/tutorials/configuration/configure-persistent-volume-storage/
- Add volumes and volume mounts to the deployment
- Load JWT_SECRET from a kubernetes secret, created with
```
kubectl create secret generic jwt-secret \
    --from-literal=value=$JWT_SECRET
```
- Create database url configmap and load it as environement variable in the deployment
- Move PVC from hostPath to GKE-managed.