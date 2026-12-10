/* DriveTrace AI - QNX Multi-Vehicle Event Recorder */

#define _POSIX_C_SOURCE 200809L

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <time.h>
#include <math.h>
#include <errno.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <sys/stat.h>
#include <openssl/evp.h>


/* ==========================================
   CONFIGURATION
   ========================================== */

#define PORT 9000

#define CARS 8

#define CAPACITY 256

#define PRE 10.0
#define POST 10.0

#define GAP 0.5

#ifndef ROOT
#define ROOT "/data/drivetrace"
#endif

#define RECORD_DIR ROOT "/recordings"

#define EVENT_DIR ROOT "/events"

/* Maximum size of each continuous log */

#define MAX_LOG (2L * 1024 * 1024)

#define HEADER \
    "timestamp_utc,vehicle_id,speed_kmh," \
    "acceleration_mps2,steering_deg,brake"


/* ==========================================
   SENSOR READING STRUCTURE
   ========================================== */

typedef struct {

    char timestamp[32];

    double tick;

    double speed;

    double acceleration;

    double steering;

    char brake[8];

} Reading;


/* ==========================================
   INDIVIDUAL VEHICLE STATE
   ========================================== */

typedef struct {

    char id[16];

    char log_path[256];

    char event_path[256];

    FILE *log;

    FILE *event;

    /* Individual rolling buffer */

    Reading history[CAPACITY];

    int head;

    int count;

    int abnormal;

    int pre_ok;

    int post_count;

    double start;

    double last;

    unsigned long records;

    unsigned sequence;

} Vehicle;


/* Eight independent vehicle states */

static Vehicle cars[CARS];


/* ==========================================
   CREATE STORAGE DIRECTORIES
   ========================================== */

static int make_dir(const char *path)
{
    if (mkdir(path, 0755) == 0) {

        return 1;
    }

    struct stat st;

    return errno == EEXIST &&
           stat(path, &st) == 0 &&
           S_ISDIR(st.st_mode);
}


/* ==========================================
   TIMESTAMP GENERATION
   ========================================== */

static int stamp(Reading *r)
{
    struct timespec wall;

    struct timespec mono;

    struct tm utc;

    char base[24];

    if (clock_gettime(
            CLOCK_REALTIME,
            &wall
        ) ||
        clock_gettime(
            CLOCK_MONOTONIC,
            &mono
        )) {

        return 0;
    }

    if (!gmtime_r(&wall.tv_sec, &utc) ||
        !strftime(
            base,
            sizeof base,
            "%Y-%m-%dT%H:%M:%S",
            &utc
        )) {

        return 0;
    }

    snprintf(
        r->timestamp,
        sizeof r->timestamp,
        "%s.%03dZ",
        base,
        (int)(wall.tv_nsec / 1000000)
    );

    r->tick =
        (double)mono.tv_sec +
        mono.tv_nsec / 1e9;

    return 1;
}


/* ==========================================
   WRITE CSV READING
   ========================================== */

static int row(
    FILE *f,
    const Vehicle *v,
    const Reading *r,
    const char *stage
)
{
    if (fprintf(
            f,
            "%s,%s,%.2f,%.2f,%.2f,%s",
            r->timestamp,
            v->id,
            r->speed,
            r->acceleration,
            r->steering,
            r->brake
        ) < 0) {

        return 0;
    }

    if (stage &&
        fprintf(f, ",%s", stage) < 0) {

        return 0;
    }

    return fputc('\n', f) != EOF &&
           fflush(f) == 0;
}


/* ==========================================
   FEATURE 1: CONTINUOUS RECORDING
   ========================================== */

static int open_log(Vehicle *v)
{
    v->log = fopen(
        v->log_path,
        "a+"
    );

    if (!v->log ||
        fseek(v->log, 0, SEEK_END)) {

        return 0;
    }

    long size = ftell(v->log);

    if (size < 0) {

        return 0;
    }

    /* Add CSV header to an empty file */

    if (size == 0 &&
        (fprintf(v->log, HEADER "\n") < 0 ||
         fflush(v->log))) {

        return 0;
    }

    return 1;
}


/* Continuously record every received reading */

static int continuous(
    Vehicle *v,
    const Reading *r
)
{
    long size = ftell(v->log);

    if (size < 0) {

        return 0;
    }

    /* Limit continuous log storage */

    if (size >= MAX_LOG) {

        char old[300];

        snprintf(
            old,
            sizeof old,
            "%s.old",
            v->log_path
        );

        int ok = fclose(v->log) == 0;

        v->log = NULL;

        if (!ok ||
            rename(v->log_path, old) ||
            !open_log(v)) {

            return 0;
        }
    }

    if (!row(v->log, v, r, NULL)) {

        return 0;
    }

    v->records++;

    return 1;
}


/* ==========================================
   PER-VEHICLE ROLLING BUFFER
   ========================================== */

static int oldest(const Vehicle *v)
{
    return (
        v->head -
        v->count +
        CAPACITY
    ) % CAPACITY;
}


/* Remove readings older than 10 seconds */

static void prune(
    Vehicle *v,
    double now
)
{
    while (
        v->count &&
        now - v->history[oldest(v)].tick > PRE
    ) {

        v->count--;
    }
}


/* Store latest reading in rolling buffer */

static void remember(
    Vehicle *v,
    const Reading *r
)
{
    prune(v, r->tick);

    v->history[v->head] = *r;

    v->head =
        (v->head + 1) % CAPACITY;

    if (v->count < CAPACITY) {

        v->count++;
    }
}


/* ==========================================
   SMART EVENT DETECTION
   ========================================== */

static const char *detect(const Reading *r)
{
    /* Suspected collision */

    if (r->acceleration <= -10.0) {

        return "SUSPECTED_COLLISION";
    }

    /* Harsh braking */

    if (!strcmp(r->brake, "ON") &&
        r->acceleration <= -6.0) {

        return "HARSH_BRAKING";
    }

    /* Sudden steering */

    if (fabs(r->steering) >= 45.0) {

        return "SUDDEN_STEERING";
    }

    return NULL;
}


/* ==========================================
   FEATURE 3: SHA-256 CHECKSUM
   ========================================== */

static int checksum(const char *path)
{
    FILE *f = fopen(path, "rb");

    if (!f) {

        return 0;
    }

    EVP_MD_CTX *ctx = EVP_MD_CTX_new();

    unsigned char buf[4096];

    unsigned char hash[EVP_MAX_MD_SIZE];

    unsigned len = 0;

    size_t n;

    int ok =
        ctx &&
        EVP_DigestInit_ex(
            ctx,
            EVP_sha256(),
            NULL
        ) == 1;

    /* Read event file and calculate hash */

    while (
        ok &&
        (n = fread(
            buf,
            1,
            sizeof buf,
            f
        )) != 0
    ) {

        ok = EVP_DigestUpdate(
            ctx,
            buf,
            n
        ) == 1;
    }

    if (ferror(f)) {

        ok = 0;
    }

    if (ok) {

        ok =
            EVP_DigestFinal_ex(
                ctx,
                hash,
                &len
            ) == 1 &&
            len == 32;
    }

    EVP_MD_CTX_free(ctx);

    fclose(f);

    if (!ok) {

        return 0;
    }

    /* Prepare checksum filename */

    char out[320];

    char tmp[340];

    snprintf(
        out,
        sizeof out,
        "%s.sha256",
        path
    );

    snprintf(
        tmp,
        sizeof tmp,
        "%s.part",
        out
    );

    f = fopen(tmp, "w");

    if (!f) {

        return 0;
    }

    /* Write SHA-256 hash */

    for (unsigned i = 0; i < len; i++) {

        if (fprintf(
                f,
                "%02x",
                hash[i]
            ) < 0) {

            ok = 0;
        }
    }

    if (fputc('\n', f) == EOF ||
        fflush(f) ||
        fsync(fileno(f))) {

        ok = 0;
    }

    if (fclose(f)) {

        ok = 0;
    }

    if (!ok || rename(tmp, out)) {

        remove(tmp);

        return 0;
    }

    printf(
        "[SHA-256 GENERATED] %s\n",
        out
    );

    return 1;
}


/* ==========================================
   FEATURE 2: EVENT PRESERVATION
   ========================================== */

/* Complete an event recording */

static void finish(
    Vehicle *v,
    int complete
)
{
    if (!v->event) {

        return;
    }

    int ok = fflush(v->event) == 0;

    if (fsync(fileno(v->event))) {

        ok = 0;
    }

    if (fclose(v->event)) {

        ok = 0;
    }

    v->event = NULL;

    char final[300];

    /* Require sufficient pre-event history */

    complete =
        complete &&
        ok &&
        v->pre_ok;

    snprintf(
        final,
        sizeof final,
        "%s%s",
        v->event_path,
        complete
            ? ".csv"
            : ".incomplete.csv"
    );

    char tmp[300];

    snprintf(
        tmp,
        sizeof tmp,
        "%s.part",
        v->event_path
    );

    /* Finalize event file */

    if (rename(tmp, final)) {

        perror("Event rename");

        return;
    }

    printf(
        "[%s] %s | post readings: %d\n",
        complete
            ? "EVENT PRESERVED"
            : "INCOMPLETE EVENT",
        final,
        v->post_count
    );

    /* Automatically generate SHA-256 */

    if (!checksum(final)) {

        fprintf(
            stderr,
            "Checksum failed: %s\n",
            final
        );
    }

    fflush(stdout);
}


/* Start new incident preservation */

static void start_event(
    Vehicle *v,
    const Reading *r,
    const char *reason
)
{
    char tmp[300];

    char id[16];

    strcpy(id, v->id);

    /* Unique event filename */

    snprintf(
        v->event_path,
        sizeof v->event_path,
        "%s/%s_%lld_%ld_%u_%s",
        EVENT_DIR,
        id,
        (long long)time(NULL),
        (long)getpid(),
        ++v->sequence,
        reason
    );

    snprintf(
        tmp,
        sizeof tmp,
        "%s.part",
        v->event_path
    );

    v->event = fopen(tmp, "w");

    if (!v->event) {

        perror("Create event");

        return;
    }

    v->start = r->tick;

    v->post_count = 0;

    /* Remove expired pre-event readings */

    prune(v, r->tick);

    /* Check whether prehistory is sufficient */

    v->pre_ok =
        v->count > 0 &&
        r->tick -
        v->history[oldest(v)].tick >= PRE - GAP;

    printf(
        "\n[INCIDENT DETECTED] %s %s "
        "| pre readings: %d\n",
        v->id,
        reason,
        v->count
    );

    /* Event CSV header */

    if (fprintf(
            v->event,
            HEADER ",stage\n"
        ) < 0) {

        finish(v, 0);

        return;
    }

    /* Preserve previous 10 seconds */

    for (int i = 0; i < v->count; i++) {

        int index =
            (oldest(v) + i) % CAPACITY;

        if (!row(
                v->event,
                v,
                &v->history[index],
                "PRE_EVENT"
            )) {

            finish(v, 0);

            return;
        }
    }

    /* Preserve triggering reading */

    if (!row(
            v->event,
            v,
            r,
            "EVENT"
        )) {

        finish(v, 0);
    }
}


/* ==========================================
   RESET VEHICLE SESSION
   ========================================== */

static void reset(Vehicle *v)
{
    /* Preserve interrupted event as incomplete */

    finish(v, 0);

    v->head = 0;

    v->count = 0;

    v->abnormal = 0;

    v->last = 0;
}


/* ==========================================
   RECEIVE AND VALIDATE TELEMETRY
   ========================================== */

static int process(const char *msg)
{
    Reading r = {0};

    char id[16];

    char extra;

    /* Parse five sensor fields */

    int fields = sscanf(
        msg,
        "%15[^,],%lf,%lf,%lf,%7[^,\r\n]%c",
        id,
        &r.speed,
        &r.acceleration,
        &r.steering,
        r.brake,
        &extra
    );

    /* Validate sensor values */

    if (fields != 5 ||
        !isfinite(r.speed) ||
        !isfinite(r.acceleration) ||
        !isfinite(r.steering) ||
        r.speed < 0 ||
        r.speed > 100 ||
        fabs(r.steering) > 90 ||
        fabs(r.acceleration) > 100 ||
        (strcmp(r.brake, "ON") &&
         strcmp(r.brake, "OFF"))) {

        fprintf(
            stderr,
            "Rejected telemetry: %s\n",
            msg
        );

        return 1;
    }

    /* Find matching vehicle */

    Vehicle *v = NULL;

    for (int i = 0; i < CARS; i++) {

        if (!strcmp(id, cars[i].id)) {

            v = &cars[i];

            break;
        }
    }

    if (!v) {

        fprintf(
            stderr,
            "Unknown vehicle: %s\n",
            id
        );

        return 1;
    }

    /* Generate QNX timestamp */

    if (!stamp(&r)) {

        perror("Timestamp");

        return 0;
    }

    /* Feature 1: Continuous recording */

    if (!continuous(v, &r)) {

        perror("Continuous recording");

        return 0;
    }

    /* Detect interruption in telemetry */

    if (
        v->last &&
        r.tick - v->last > GAP
    ) {

        reset(v);
    }

    v->last = r.tick;

    /* Detect incident using sensor values */

    const char *reason = detect(&r);

    /* Feature 2: Event-based preservation */

    if (v->event) {

        /* Preserve post-event readings */

        if (!row(
                v->event,
                v,
                &r,
                "POST_EVENT"
            )) {

            finish(v, 0);

        } else {

            v->post_count++;

            /* Complete after 10 seconds */

            if (r.tick - v->start >= POST) {

                finish(v, 1);
            }
        }

    } else if (
        reason &&
        !v->abnormal
    ) {

        /* Start new incident */

        start_event(v, &r, reason);
    }

    /* Prevent repeated events */

    v->abnormal = reason != NULL;

    /* Maintain rolling buffer */

    remember(v, &r);

    /* Display recording status once per second */

    static double last_status;

    if (r.tick - last_status >= 1) {

        last_status = r.tick;

        printf(
            "\n--- LIVE VEHICLE RECORDING ---\n"
        );

        for (int i = 0; i < CARS; i++) {

            printf(
                "%s | Recorded: %lu | "
                "Buffer: %d | Event: %s\n",
                cars[i].id,
                cars[i].records,
                cars[i].count,
                cars[i].event
                    ? "CAPTURING"
                    : "IDLE"
            );
        }

        fflush(stdout);
    }

    return 1;
}


/* ==========================================
   MAIN TCP SERVER
   ========================================== */

int main(void)
{
    int server = -1;

    int result = EXIT_FAILURE;

    /* Create QNX storage directories */

    if (!make_dir(ROOT) ||
        !make_dir(RECORD_DIR) ||
        !make_dir(EVENT_DIR)) {

        perror("Storage directories");

        return result;
    }

    /* Initialize all eight vehicles */

    for (int i = 0; i < CARS; i++) {

        Vehicle *v = &cars[i];

        snprintf(
            v->id,
            sizeof v->id,
            "CAR-%03d",
            i + 1
        );

        /* Separate continuous CSV for each car */

        snprintf(
            v->log_path,
            sizeof v->log_path,
            "%s/CAR-%03d_telemetry.csv",
            RECORD_DIR,
            i + 1
        );

        if (!open_log(v)) {

            perror("Open recording");

            goto cleanup;
        }

        printf(
            "[RECORDING READY] %s\n",
            v->log_path
        );
    }

    /* Create TCP socket */

    server = socket(
        AF_INET,
        SOCK_STREAM,
        0
    );

    if (server < 0) {

        perror("Socket");

        goto cleanup;
    }

    int one = 1;

    struct sockaddr_in addr = {0};

    addr.sin_family = AF_INET;

    addr.sin_port = htons(PORT);

    addr.sin_addr.s_addr =
        htonl(INADDR_ANY);

    /* Configure TCP server */

    if (setsockopt(
            server,
            SOL_SOCKET,
            SO_REUSEADDR,
            &one,
            sizeof one
        ) ||
        bind(
            server,
            (struct sockaddr *)&addr,
            sizeof addr
        ) ||
        listen(server, 5)) {

        perror("Server setup");

        goto cleanup;
    }

    /* Display application information */

    puts(
        "\n========================================"
    );

    puts(
        "DriveTrace AI - QNX Multi-Vehicle Recorder"
    );

    puts(
        "========================================"
    );

    puts("TCP server port: 9000");

    puts("Supported vehicles: 8");

    puts("Continuous recording: ENABLED");

    puts("Smart event detection: ENABLED");

    puts("Event preservation: ENABLED");

    puts("Pre-event history: 10 seconds");

    puts("Post-event capture: 10 seconds");

    puts("Checksum: SHA-256");

    puts(
        "========================================"
    );

    int running = 1;

    /* Accept simulator connections */

    while (running) {

        puts(
            "\nWaiting for vehicle simulator..."
        );

        fflush(stdout);

        int client = accept(
            server,
            NULL,
            NULL
        );

        if (client < 0) {

            if (errno == EINTR) {

                continue;
            }

            perror("Accept");

            break;
        }

        puts("Highway simulator connected!");

        char buf[1024];

        char line[256];

        size_t used = 0;

        int discard = 0;

        /* Receive live telemetry */

        while (running) {

            ssize_t n = recv(
                client,
                buf,
                sizeof buf,
                0
            );

            if (n < 0 && errno == EINTR) {

                continue;
            }

            if (n <= 0) {

                if (n < 0) {

                    perror("Receive failed");
                }

                break;
            }

            /* Reconstruct complete TCP messages */

            for (
                ssize_t i = 0;
                i < n && running;
                i++
            ) {

                if (buf[i] == '\n') {

                    if (!discard) {

                        line[used] = '\0';

                        running = process(line);
                    }

                    used = 0;

                    discard = 0;

                } else if (!discard) {

                    if (!buf[i] ||
                        used == sizeof line - 1) {

                        discard = 1;

                    } else {

                        line[used++] = buf[i];
                    }
                }
            }
        }

        close(client);

        /* Reset vehicle buffers after disconnect */

        for (int i = 0; i < CARS; i++) {

            reset(&cars[i]);
        }

        puts("Simulator disconnected.");
    }


/* ==========================================
   CLEANUP
   ========================================== */

cleanup:

    if (server >= 0) {

        close(server);
    }

    for (int i = 0; i < CARS; i++) {

        finish(&cars[i], 0);

        if (cars[i].log) {

            fclose(cars[i].log);
        }
    }

    return result;
}