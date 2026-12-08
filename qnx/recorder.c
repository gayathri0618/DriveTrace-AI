/* DriveTrace AI - QNX Vehicle Event Recorder */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <time.h>
#include <math.h>
#include <sys/socket.h>
#include <netinet/in.h>

#define PORT 9000
#define LOG_FILE "/tmp/vehicle_data.csv"
#define BUFFER_SIZE 1024

/* Validate and record a complete sensor message */
void record_data(const char *message, FILE *file)
{
    float speed, acceleration, steering;
    char brake[8];
    char extra;

    /* Extract sensor values */
    int fields = sscanf(message, "%f,%f,%f,%7[^,\r\n]%c",
                        &speed, &acceleration,
                        &steering, brake, &extra);

    /* Validate sensor data */
    if (fields != 4 ||
        !isfinite(speed) ||
        !isfinite(acceleration) ||
        !isfinite(steering) ||
        speed < 0 || speed > 100 ||
        steering < -30 || steering > 30 ||
        (strcmp(brake, "ON") != 0 &&
         strcmp(brake, "OFF") != 0)) {

        printf("Invalid sensor data: %s\n", message);
        return;
    }

    /* Generate timestamp */
    time_t now = time(NULL);
    struct tm *time_info = gmtime(&now);
    char timestamp[32];

    if (time_info == NULL) {
        fprintf(stderr, "Timestamp generation failed\n");
        return;
    }

    strftime(timestamp, sizeof(timestamp),
             "%Y-%m-%dT%H:%M:%SZ", time_info);

    /* Save sensor values to CSV */
    if (fprintf(file, "%s,%.2f,%.2f,%.2f,%s\n",
                timestamp, speed, acceleration,
                steering, brake) < 0 ||
        fflush(file) != 0) {

        perror("Recording failed");
        exit(EXIT_FAILURE);
    }

    /* Display recorded data */
    printf("[%s] Speed: %.2f km/h | "
           "Acceleration: %.2f m/s2 | "
           "Steering: %.2f degrees | Brake: %s\n",
           timestamp, speed, acceleration,
           steering, brake);

    fflush(stdout);
}

int main(void)
{
    int server_fd, client_fd;
    struct sockaddr_in address = {0};

    char buffer[BUFFER_SIZE];
    char message[BUFFER_SIZE];

    ssize_t bytes_received;

    /* Open CSV recording file */
    FILE *file = fopen(LOG_FILE, "a+");

    if (file == NULL) {
        perror("Cannot open recording file");
        return 1;
    }

    /* Add CSV header if file is empty */
    fseek(file, 0, SEEK_END);

    if (ftell(file) == 0) {
        fprintf(file,
                "timestamp_utc,speed_kmh,acceleration_mps2,"
                "steering_deg,brake\n");
        fflush(file);
    }

    /* Create TCP socket */
    server_fd = socket(AF_INET, SOCK_STREAM, 0);

    if (server_fd < 0) {
        perror("Socket creation failed");
        fclose(file);
        return 1;
    }

    int option = 1;

    setsockopt(server_fd, SOL_SOCKET, SO_REUSEADDR,
               &option, sizeof(option));

    /* Configure server */
    address.sin_family = AF_INET;
    address.sin_addr.s_addr = INADDR_ANY;
    address.sin_port = htons(PORT);

    /* Bind socket */
    if (bind(server_fd, (struct sockaddr *)&address,
             sizeof(address)) < 0) {

        perror("Bind failed");
        close(server_fd);
        fclose(file);
        return 1;
    }

    /* Listen for connections */
    if (listen(server_fd, 5) < 0) {
        perror("Listen failed");
        close(server_fd);
        fclose(file);
        return 1;
    }

    printf("DriveTrace AI - QNX Vehicle Recorder\n");
    printf("Server started on port %d\n", PORT);
    printf("Recording file: %s\n", LOG_FILE);

    while (1) {

        printf("Waiting for vehicle simulator...\n");
        fflush(stdout);

        client_fd = accept(server_fd, NULL, NULL);

        if (client_fd < 0) {
            perror("Connection failed");
            continue;
        }

        printf("Vehicle simulator connected!\n");
        fflush(stdout);

        size_t message_length = 0;
        int discard_message = 0;

        /* Receive incoming sensor data */
        while ((bytes_received = recv(client_fd, buffer,
                                      sizeof(buffer), 0)) > 0) {

            /* Separate complete sensor messages */
            for (ssize_t i = 0; i < bytes_received; i++) {

                if (buffer[i] == '\n') {

                    if (!discard_message) {
                        message[message_length] = '\0';
                        record_data(message, file);
                    }

                    message_length = 0;
                    discard_message = 0;

                } else if (!discard_message) {

                    if (message_length < sizeof(message) - 1) {
                        message[message_length++] = buffer[i];
                    } else {
                        printf("Oversized message rejected\n");
                        discard_message = 1;
                    }
                }
            }
        }

        if (bytes_received < 0) {
            perror("Receive failed");
        }

        printf("Simulator disconnected.\n");
        close(client_fd);
    }

    fclose(file);
    close(server_fd);

    return 0;
}