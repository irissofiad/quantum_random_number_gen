from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2 as Sampler
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
from qiskit import QuantumCircuit
from qiskit_ibm_runtime import QiskitRuntimeService
import matplotlib.pyplot as plt
from qiskit.visualization import plot_histogram
import numpy as np
from qiskit_aer import AerSimulator # Έχει γινει: pip install qiskit-aer
import time
import scipy.special as special
import scipy.stats as stats





# Σύνδεση με IBM
service = QiskitRuntimeService(channel="ibm_quantum_platform", token="65DTKMQLZ09WiIklhD_NAtSYDpOEfrayuHS6fv6oBDpH")

from qiskit_ibm_runtime import QiskitRuntimeService

# Αποθήκευση του λογαριασμού
QiskitRuntimeService.save_account(
    channel="ibm_quantum_platform", 
    token="65DTKMQLZ09WiIklhD_NAtSYDpOEfrayuHS6fv6oBDpH", 
    overwrite=True
)


#Επιλογή του λιγότερο φορτωμένου πραγματικού κβαντικού υπολογιστή
backend = service.least_busy(operational=True, simulator=False)
print(f"Επιλέχθηκε ο κβαντικός υπολογιστής: {backend.name}")





####  SIMULATION DATA #####

# Δημιουργία του κυκλώματος
circuit = QuantumCircuit(1, 1)
circuit.h(0)
circuit.measure(0, 0)

#Μετατροπη σε ISA Circuit
pm = generate_preset_pass_manager(optimization_level=1, backend=backend)
isa_circuit = pm.run(circuit)

# εκτέλεση του ISA circuit
sampler = Sampler(backend)
job = sampler.run([isa_circuit], shots=1024)

print(f"Η εργασία στάλθηκε με επιτυχία στο {backend.name}!")
print(f"Job ID: {job.job_id()}")


sim_circuit = QuantumCircuit(1, 1)
sim_circuit.h(0)
sim_circuit.measure(0, 0)

# Επιλογή προσομοιωτή
simulator = AerSimulator()

sim_result = simulator.run(sim_circuit, shots=1024).result()
sim_counts = sim_result.get_counts()

print("Αποτελέσματα Προσομοιωτή:", sim_counts)

# Οπτικοποίηση
plot_histogram(sim_counts)
plt.title("Ιδανική Κατανομή (Simulator)")
plt.show()





####  REAL DATA #####

# Σύνδεση
service = QiskitRuntimeService(channel="ibm_quantum_platform")

# Αρχη του Job
job = service.job(job.job_id())
status = job.status()
print(f"Η κατάσταση του Job είναι: {status}")

while status in ("RUNNING","QUEUED"):
    status = job.status()
    print(f"To job ακομα τρέχει... παρακαλώ περιμένετε")
    time.sleep(15)


#λήψη Αποτελεσμαστων
if status == 'DONE': 
    result = job.result()
    real_counts = result[0].data.c.get_counts() 
    print("Στατιστικά αποτελέσματα (0 και 1):", real_counts )
    plot_histogram(real_counts)
    plt.show() 
else:
    print("Παρουσιάστηκε σφάλμα κατά την εκτέλεση στο hardware.")






#### ΓΡΑΦΗΜΑ ####

# Εφοσον και αν παραχθούν αληθινά δεδομενά
if status == 'DONE':
    ####  CHECKS #####
    total_shots = 1024
    sim_ones = sim_counts.get('1', 0) 
    real_ones = real_counts.get('1', 0) 


    # Ανακατασκευη Ακολουθιας
    real_data = np.array([1] * real_ones + [0] * (total_shots - real_ones))
    sim_data = np.array([1] * sim_ones + [0] * (total_shots - sim_ones))

    # Ανακατεύουμε τη σειρά τυχαία
    np.random.shuffle(real_data)
    np.random.shuffle(sim_data)

    # Υπολογισμός Καμπύλης Σύγκλησης
    real_probs = np.cumsum(real_data) / (np.arange(total_shots) + 1)
    sim_probs = np.cumsum(sim_data) / (np.arange(total_shots) + 1)

    # Γράφημα
    plt.figure(figsize=(12, 6))
    plt.plot(sim_probs, label='Simulator (Ideal Convergence)', color='#648fff', linewidth=2)
    plt.plot(real_probs, label=f'IBM Hardware Job: {job.job_id()}', color='#dc267f', linewidth=2)

    # Μετατροπή των counts σε bitstream
    bitstream = "".join([str(bit) for bit in real_data])
    print(f"Δείγμα των πρώτων 64 bits: {bitstream[:64]}")

    plt.axhline(y=0.5, color='black', linestyle='--', label='Theoretical Ideal (0.5)')
    plt.ylim(0.4, 0.6)
    plt.xlabel('Αριθμός Δειγμάτων (Shots)')
    plt.ylabel('Σχετική Συχνότητα Εμφάνισης "1"')
    plt.title('Καμπύλη Σύγκλισης Τυχαιότητας (Convergence Plot)')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.show()








    #### RUNS TEST ####

    def nist_runs_test(bitstream_list):
        # Μετατροπή σε numpy array για ευκολία υπολογισμών
        epsilon = np.array(bitstream_list)
        n = len(epsilon)
        
        # Υπολογισμός της αναλογίας των άσων
        pi = np.sum(epsilon) / n
        
        # Αν η αναλογία αποκλίνει πολύ από το 0.5, στοπ
        if abs(pi - 0.5) >= (2 / np.sqrt(n)):
            print("Η συχνότητα των bits αποκλίνει υπερβολικά.")
            return 0.0, False

        # Υπολογισμός του συνολικού αριθμού των Runs 
        v_n = 1 
        for i in range(n - 1):
            if epsilon[i] != epsilon[i + 1]:
                v_n += 1
                
        # Υπολογισμός της τιμής P-value χρησιμοποιώντας τη συμπληρωματική συνάρτηση σφάλματος (erfc)
        numerator = abs(v_n - 2 * n * pi * (1 - pi))
        denominator = 2 * np.sqrt(2 * n) * pi * (1 - pi)
        
        p_value = special.erfc(numerator / denominator)
        
        # Κριτήριο επιτυχίας: p-value >= 0.01
        success = p_value >= 0.01
        
        return p_value, success

    p_val, passed = nist_runs_test(real_data)

    print(f"--- Αποτελέσματα NIST Runs Test για το IBM Job ---")
    print(f"Συνολικά Bits: {total_shots}")
    print(f"Εμφανίσεις του '1': {real_ones}")
    print(f"P-value: {p_val:.5f}")
    print(f"Στατιστικά Έγκυρη Τυχαιότητα; {'ΝΑΙ (Πέρασε)' if passed else 'ΟΧΙ (Απέτυχε)'}")







    #### LONGEST RUNS OF ONES BLOCK ####
    def nist_longest_run_of_ones_block(bitstream_list):
        epsilon = np.array(bitstream_list)
        n = len(epsilon)
        
        M = 8    # Μέγεθος block σύμφωνα με το NIST για n=1024
        N = 128  # Αριθμός των blocks (128 * 8 = 1024)
        
        # Θεωρητικές πιθανότητες του NIST για M=8
        pi = [0.21484375, 0.3671875, 0.23046875, 0.1875]
        
        # Πίνακας για την καταγραφή των συχνοτήτων 
        v = [0, 0, 0, 0]
        
        # Επεξεργασία κάθε block ξεχωριστά
        for i in range(N):
            block = epsilon[i * M : (i + 1) * M]
            
            max_run = 0
            current_run = 0
            for bit in block:
                if bit == 1:
                    current_run += 1
                    if current_run > max_run:
                        max_run = current_run
                else:
                    current_run = 0
                    
            # Κατάταξη στην αντίστοιχη κατηγορία
            if max_run <= 1:
                v[0] += 1
            elif max_run == 2:
                v[1] += 1
            elif max_run == 3:
                v[2] += 1
            else: # max_run >= 4
                v[3] += 1

        # Υπολογισμός της στατιστικής τιμής (X^2)
        x_square = 0.0
        for k in range(4):
            expected = N * pi[k]
            x_square += ((v[k] - expected) ** 2) / expected
            
        # P-value 
        p_value = stats.chisquare(f_obs=v, f_exp=[N * p for p in pi])[1]
        
        success = p_value >= 0.01
        return p_value, success





    p_val_longest, passed_longest = nist_longest_run_of_ones_block(real_data)

    print(f"--- Αποτελέσματα NIST Longest Run of Ones ---")
    print(f"P-value: {p_val_longest:.5f}")
    print(f"Στατιστικά Έγκυρη Τυχαιότητα; {'ΝΑΙ (Πέρασε)' if passed_longest else 'ΟΧΙ (Απέτυχε)'}")