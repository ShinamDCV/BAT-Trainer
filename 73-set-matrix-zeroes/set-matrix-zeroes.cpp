class Solution {
public:
    void setZeroes(vector<vector<int>>& matrix) {

        int row_numb = matrix.size();
        int col_numb = matrix[0].size();
        int col0 = 1;
        // to avoid overlap of first element as first row and first col is chose to track.

        for (int r=0; r<row_numb; r++)
        {
            for (int c=0; c<col_numb; c++)
            {
                int el = matrix[r][c];
                if (el == 0)
                {
                    if (c == 0)
                    {
                        col0 = 0;
                        matrix[r][0] = 0;
                    } 
                    else
                    {
                        matrix[0][c] = 0;
                        matrix[r][0] = 0;
                    }
                }
            }
        }
        //Tracking done.

        //Skipping the tracker col and rows for now.
        for (int r=1; r<row_numb; r++)
        {
            for (int c=1; c<col_numb; c++)
            {
                if (matrix[r][0] == 0 || matrix[0][c] == 0) matrix[r][c] = 0; 
            }     
        }

        //First changing the splitted tracker as it is dependent on the other.
        if (matrix[0][0] == 0) 
        {
            for (int c=1; c<col_numb; c++)
            {
                matrix[0][c] = 0;
            }   
        }

        //Changing the non-splitted tracker
        if (col0 == 0)
        {
            for (int r=0; r<row_numb; r++)
            {
                matrix[r][0] = 0;
            }
        }
        
        
    }
};